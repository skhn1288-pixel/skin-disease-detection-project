import os
from datetime import datetime, timedelta, timezone

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import func, or_

from app.decorators import ensure_prediction_owner, user_only
from app.extensions import db
from app.models import Disease, MedicineSuggestion, Prediction, Precaution, User
from app.services.image_util import save_user_image
from app.services.predictor import predict_image

bp = Blueprint("user", __name__)

_MAX_TITLE = 200
_MAX_NOTES = 4000


@bp.context_processor
def inject_sidebar_user():
    uid = session.get("user_id")
    if not uid:
        return {"user_for_sidebar": None}
    return {"user_for_sidebar": db.session.get(User, uid)}


@bp.route("/dashboard")
@user_only
def dashboard():
    uid = session["user_id"]
    user = db.session.get(User, uid)
    total_uploads = Prediction.query.filter_by(user_id=uid).count()
    total_predictions = total_uploads
    unique_conditions = (
        db.session.query(Prediction.disease_name)
        .filter_by(user_id=uid)
        .distinct()
        .count()
    )
    avg_conf = (
        db.session.query(func.avg(Prediction.confidence))
        .filter_by(user_id=uid)
        .scalar()
    )
    avg_confidence_pct = round(float(avg_conf or 0) * 100, 2)
    recent = (
        Prediction.query.filter_by(user_id=uid)
        .order_by(Prediction.created_at.desc())
        .limit(8)
        .all()
    )
    last_analysis = recent[0] if recent else None
    return render_template(
        "user/dashboard.html",
        user=user,
        total_uploads=total_uploads,
        total_predictions=total_predictions,
        unique_conditions=unique_conditions,
        avg_confidence_pct=avg_confidence_pct,
        recent=recent,
        last_analysis=last_analysis,
    )


@bp.route("/profile", methods=["GET", "POST"])
@user_only
def profile():
    uid = session["user_id"]
    user = db.session.get(User, uid)
    if request.method == "POST":
        section = request.form.get("update_section", "identity")
        if section == "contact":
            phone = (request.form.get("phone") or "").strip() or None
            organization = (request.form.get("organization") or "").strip() or None
            country = (request.form.get("country") or "").strip() or None
            user.phone = phone[:32] if phone else None
            user.organization = organization[:120] if organization else None
            user.country = country[:80] if country else None
            db.session.commit()
            flash("Contact details saved.", "success")
            return redirect(url_for("user.profile"))

        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        username = (request.form.get("username") or "").strip()
        if not all([full_name, email, username]):
            flash("Full name, email, and username are required.", "error")
            return render_template("user/profile.html", user=user)

        dup = User.query.filter(
            User.id != uid, (User.email == email) | (User.username == username)
        ).first()
        if dup:
            flash("Email or username is already in use.", "error")
            return render_template("user/profile.html", user=user)

        user.full_name = full_name
        user.email = email
        user.username = username
        session["username"] = username
        db.session.commit()
        flash("Identity updated successfully.", "success")
        return redirect(url_for("user.profile"))

    return render_template("user/profile.html", user=user)


@bp.route("/profile/password", methods=["POST"])
@user_only
def change_password():
    uid = session["user_id"]
    user = db.session.get(User, uid)
    old = request.form.get("old_password") or ""
    new = request.form.get("new_password") or ""
    confirm = request.form.get("confirm_password") or ""
    if not user.check_password(old):
        flash("Current password is incorrect.", "error")
        return redirect(url_for("user.profile"))
    if len(new) < 8:
        flash("New password must be at least 8 characters.", "error")
        return redirect(url_for("user.profile"))
    if new != confirm:
        flash("New password and confirmation do not match.", "error")
        return redirect(url_for("user.profile"))
    user.set_password(new)
    db.session.commit()
    flash("Password changed successfully.", "success")
    return redirect(url_for("user.profile"))


@bp.route("/upload", methods=["GET", "POST"])
@user_only
def upload():
    uid = session["user_id"]
    if request.method == "POST":
        max_img = current_app.config.get("MAX_IMAGE_UPLOAD_BYTES", 8 * 1024 * 1024)
        cl = request.content_length
        if cl is not None and cl > max_img:
            flash(
                f"Upload too large. Skin images must be under {max_img // (1024 * 1024)} MB.",
                "error",
            )
            return redirect(url_for("user.upload"))

        case_title = (request.form.get("case_title") or "").strip()
        if len(case_title) > _MAX_TITLE:
            flash("Case title is too long.", "error")
            return redirect(url_for("user.upload"))

        file = request.files.get("image")
        rel, err = save_user_image(file, uid)
        if err:
            flash(err, "error")
            return redirect(url_for("user.upload"))

        abs_path = os.path.join(current_app.config["UPLOAD_FOLDER"], *rel.split("/"))

        disease, confidence, pred_err, gradcam_rel = predict_image(abs_path, user_id=uid)
        if pred_err:
            flash(pred_err, "error")
            try:
                os.remove(abs_path)
            except OSError:
                pass
            return redirect(url_for("user.upload"))

        pred = Prediction(
            user_id=uid,
            image_path=rel,
            disease_name=disease or "Unknown",
            confidence=confidence or 0.0,
            title=case_title or None,
            gradcam_path=gradcam_rel,
        )
        db.session.add(pred)
        db.session.commit()
        flash("Analysis complete.", "success")
        return redirect(url_for("user.prediction_detail", prediction_id=pred.id))

    return render_template("user/upload.html")


def _prediction_context(pred: Prediction):
    disease = Disease.query.filter_by(name=pred.disease_name).first()
    precautions = []
    medicines = []
    if disease:
        precautions = disease.precautions.order_by(Precaution.sort_order).all()
        medicines = disease.medicines.order_by(MedicineSuggestion.sort_order).all()
    return disease, precautions, medicines


@bp.route("/predictions/<int:prediction_id>")
@user_only
def prediction_detail(prediction_id):
    uid = session["user_id"]
    pred = ensure_prediction_owner(prediction_id, uid)
    disease, precautions, medicines = _prediction_context(pred)
    user = db.session.get(User, uid)
    return render_template(
        "user/result.html",
        prediction=pred,
        precautions=precautions,
        medicines=medicines,
        user=user,
    )


@bp.route("/predictions/<int:prediction_id>/update", methods=["POST"])
@user_only
def update_prediction(prediction_id):
    uid = session["user_id"]
    pred = ensure_prediction_owner(prediction_id, uid)
    title = (request.form.get("title") or "").strip()
    user_notes = (request.form.get("user_notes") or "").strip()
    if len(title) > _MAX_TITLE:
        flash("Title is too long.", "error")
        return redirect(url_for("user.prediction_detail", prediction_id=prediction_id))
    if len(user_notes) > _MAX_NOTES:
        flash("Notes exceed the maximum length.", "error")
        return redirect(url_for("user.prediction_detail", prediction_id=prediction_id))
    pred.title = title or None
    pred.user_notes = user_notes or None
    pred.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    flash("Case details saved.", "success")
    return redirect(url_for("user.prediction_detail", prediction_id=prediction_id))


@bp.route("/predictions/<int:prediction_id>/report")
@user_only
def prediction_report(prediction_id):
    uid = session["user_id"]
    pred = ensure_prediction_owner(prediction_id, uid)
    disease, precautions, medicines = _prediction_context(pred)
    user = db.session.get(User, uid)
    resp = render_template(
        "user/report.html",
        prediction=pred,
        disease=disease,
        precautions=precautions,
        medicines=medicines,
        user=user,
    )
    if request.args.get("download") == "1":
        from flask import Response

        filename = f"skin-report-{prediction_id}.html"
        return Response(
            resp,
            mimetype="text/html",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    return resp


@bp.route("/analyses")
@user_only
def analyses():
    """Alias for history — professional URL."""
    return redirect(url_for("user.history", **request.args))


@bp.route("/history")
@user_only
def history():
    uid = session["user_id"]
    q = Prediction.query.filter_by(user_id=uid)
    disease_q = (request.args.get("disease") or "").strip()
    date_s = (request.args.get("date") or "").strip()
    recent = (request.args.get("recent") or "all").strip()
    search = (request.args.get("q") or "").strip()

    if search:
        term = f"%{search}%"
        q = q.filter(
            or_(
                Prediction.disease_name.ilike(term),
                Prediction.title.ilike(term),
                Prediction.user_notes.ilike(term),
            )
        )
    if disease_q:
        q = q.filter(Prediction.disease_name.ilike(f"%{disease_q}%"))
    if date_s:
        try:
            datetime.strptime(date_s, "%Y-%m-%d")
            q = q.filter(
                func.strftime("%Y-%m-%d", Prediction.created_at) == date_s
            )
        except ValueError:
            flash("Invalid date format. Use YYYY-MM-DD.", "error")
    if recent == "7":
        since = datetime.utcnow() - timedelta(days=7)
        q = q.filter(Prediction.created_at >= since)
    elif recent == "30":
        since = datetime.utcnow() - timedelta(days=30)
        q = q.filter(Prediction.created_at >= since)

    rows = q.order_by(Prediction.created_at.desc()).all()
    return render_template(
        "user/history.html", predictions=rows, filters=request.args, total_count=len(rows)
    )


@bp.route("/predictions/<int:prediction_id>/delete", methods=["POST"])
@user_only
def delete_prediction(prediction_id):
    uid = session["user_id"]
    pred = ensure_prediction_owner(prediction_id, uid)
    abs_path = os.path.join(current_app.config["UPLOAD_FOLDER"], pred.image_path)
    gc_path = None
    if pred.gradcam_path:
        gc_path = os.path.join(current_app.config["UPLOAD_FOLDER"], pred.gradcam_path)
    db.session.delete(pred)
    db.session.commit()
    try:
        if os.path.isfile(abs_path):
            os.remove(abs_path)
        if gc_path and os.path.isfile(gc_path):
            os.remove(gc_path)
    except OSError:
        pass
    flash("Prediction record removed.", "info")
    next_url = request.form.get("next") or url_for("user.history")
    if isinstance(next_url, str) and next_url.startswith("/app/"):
        return redirect(next_url)
    return redirect(url_for("user.history"))
