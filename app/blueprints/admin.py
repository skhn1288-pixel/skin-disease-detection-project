import json
import os
import uuid
from collections import Counter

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
from werkzeug.utils import secure_filename

from app.decorators import admin_only
from app.extensions import db
from app.models import (
    Disease,
    MedicineSuggestion,
    ModelArtifact,
    Prediction,
    Precaution,
    User,
)
from app.services.predictor import probe_model_output_size

bp = Blueprint("admin", __name__)


@bp.route("/dashboard")
@admin_only
def dashboard():
    total_users = User.query.filter_by(is_admin=False).count()
    total_predictions = Prediction.query.count()
    total_diseases = Disease.query.count()
    total_precautions = Precaution.query.count()
    total_medicines = MedicineSuggestion.query.count()
    recent_predictions = (
        Prediction.query.order_by(Prediction.created_at.desc()).limit(12).all()
    )
    recent_users = User.query.filter_by(is_admin=False).order_by(User.created_at.desc()).limit(8).all()
    recent_images = (
        Prediction.query.order_by(Prediction.created_at.desc()).limit(12).all()
    )
    activity = []
    for p in recent_predictions:
        u = db.session.get(User, p.user_id)
        activity.append(
            {
                "type": "prediction",
                "label": f'{u.username if u else "?"} — {p.disease_name}',
                "when": p.created_at,
            }
        )
    for u in recent_users:
        activity.append({"type": "signup", "label": f"New account: {u.username}", "when": u.created_at})
    activity.sort(key=lambda x: x["when"], reverse=True)
    activity = activity[:15]
    users_map = {u.id: u for u in User.query.all()}
    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_predictions=total_predictions,
        total_diseases=total_diseases,
        total_precautions=total_precautions,
        total_medicines=total_medicines,
        recent_predictions=recent_predictions,
        recent_images=recent_images,
        activity=activity,
        users=users_map,
    )


@bp.route("/users")
@admin_only
def users():
    q = User.query.filter_by(is_admin=False)
    name = (request.args.get("name") or "").strip()
    email = (request.args.get("email") or "").strip().lower()
    username = (request.args.get("username") or "").strip()
    if name:
        q = q.filter(User.full_name.ilike(f"%{name}%"))
    if email:
        q = q.filter(User.email.ilike(f"%{email}%"))
    if username:
        q = q.filter(User.username.ilike(f"%{username}%"))
    rows = q.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=rows, filters=request.args)


@bp.route("/users/<int:user_id>")
@admin_only
def user_detail(user_id):
    user = db.session.get(User, user_id)
    if not user or user.is_admin:
        flash("User not found.", "error")
        return redirect(url_for("admin.users"))
    preds = (
        Prediction.query.filter_by(user_id=user.id)
        .order_by(Prediction.created_at.desc())
        .all()
    )
    return render_template("admin/user_detail.html", user=user, predictions=preds)


@bp.route("/users/<int:user_id>/delete", methods=["POST"])
@admin_only
def user_delete(user_id):
    user = db.session.get(User, user_id)
    if not user or user.is_admin:
        flash("Cannot remove this account.", "error")
        return redirect(url_for("admin.users"))
    preds = Prediction.query.filter_by(user_id=user.id).all()
    base = current_app.config["UPLOAD_FOLDER"]
    for p in preds:
        path = os.path.join(base, p.image_path)
        try:
            if os.path.isfile(path):
                os.remove(path)
        except OSError:
            pass
    Prediction.query.filter_by(user_id=user.id).delete()
    db.session.delete(user)
    db.session.commit()
    flash("User and related prediction records were removed.", "info")
    return redirect(url_for("admin.users"))


@bp.route("/predictions")
@admin_only
def predictions():
    rows = Prediction.query.order_by(Prediction.created_at.desc()).limit(200).all()
    users = {u.id: u for u in User.query.all()}
    return render_template("admin/predictions.html", predictions=rows, users=users)


@bp.route("/predictions/<int:prediction_id>/delete", methods=["POST"])
@admin_only
def prediction_delete(prediction_id):
    pred = db.session.get(Prediction, prediction_id)
    if not pred:
        flash("Record not found.", "error")
        return redirect(url_for("admin.predictions"))
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], pred.image_path)
    db.session.delete(pred)
    db.session.commit()
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass
    flash("Prediction removed.", "info")
    return redirect(url_for("admin.predictions"))


@bp.route("/diseases", methods=["GET", "POST"])
@admin_only
def diseases():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        if not name:
            flash("Disease name is required.", "error")
            return redirect(url_for("admin.diseases"))
        if Disease.query.filter_by(name=name).first():
            flash("That disease category already exists.", "error")
            return redirect(url_for("admin.diseases"))
        max_order = db.session.query(db.func.max(Disease.sort_order)).scalar() or 0
        d = Disease(name=name, sort_order=max_order + 1)
        db.session.add(d)
        db.session.commit()
        flash("Disease category added.", "success")
        return redirect(url_for("admin.diseases"))
    rows = Disease.query.order_by(Disease.sort_order.asc(), Disease.id.asc()).all()
    return render_template("admin/diseases.html", diseases=rows)


@bp.route("/diseases/<int:disease_id>/edit", methods=["POST"])
@admin_only
def disease_edit(disease_id):
    d = db.session.get(Disease, disease_id)
    if not d:
        flash("Not found.", "error")
        return redirect(url_for("admin.diseases"))
    name = (request.form.get("name") or "").strip()
    if not name:
        flash("Name cannot be empty.", "error")
        return redirect(url_for("admin.diseases"))
    other = Disease.query.filter(Disease.id != disease_id, Disease.name == name).first()
    if other:
        flash("Another category already uses that name.", "error")
        return redirect(url_for("admin.diseases"))
    d.name = name
    db.session.commit()
    flash("Disease updated.", "success")
    return redirect(url_for("admin.diseases"))


@bp.route("/diseases/<int:disease_id>/delete", methods=["POST"])
@admin_only
def disease_delete(disease_id):
    d = db.session.get(Disease, disease_id)
    if not d:
        flash("Not found.", "error")
        return redirect(url_for("admin.diseases"))
    in_use = Prediction.query.filter_by(disease_name=d.name).first()
    if in_use:
        flash("Cannot delete: predictions still reference this label.", "error")
        return redirect(url_for("admin.diseases"))
    Precaution.query.filter_by(disease_id=d.id).delete()
    MedicineSuggestion.query.filter_by(disease_id=d.id).delete()
    db.session.delete(d)
    db.session.commit()
    flash("Disease category removed.", "info")
    return redirect(url_for("admin.diseases"))


@bp.route("/precautions", methods=["GET", "POST"])
@admin_only
def precautions():
    if request.method == "POST":
        disease_id = request.form.get("disease_id", type=int)
        content = (request.form.get("content") or "").strip()
        if not disease_id or not content:
            flash("Disease and precaution text are required.", "error")
            return redirect(url_for("admin.precautions"))
        p = Precaution(disease_id=disease_id, content=content, sort_order=0)
        db.session.add(p)
        db.session.commit()
        flash("Precaution added.", "success")
        return redirect(url_for("admin.precautions"))
    diseases = Disease.query.order_by(Disease.name.asc()).all()
    rows = Precaution.query.order_by(Precaution.disease_id, Precaution.sort_order).all()
    return render_template("admin/precautions.html", diseases=diseases, precautions=rows)


@bp.route("/precautions/<int:precaution_id>/edit", methods=["POST"])
@admin_only
def precaution_edit(precaution_id):
    p = db.session.get(Precaution, precaution_id)
    if not p:
        flash("Not found.", "error")
        return redirect(url_for("admin.precautions"))
    content = (request.form.get("content") or "").strip()
    if not content:
        flash("Content cannot be empty.", "error")
        return redirect(url_for("admin.precautions"))
    p.content = content
    db.session.commit()
    flash("Precaution updated.", "success")
    return redirect(url_for("admin.precautions"))


@bp.route("/precautions/<int:precaution_id>/delete", methods=["POST"])
@admin_only
def precaution_delete(precaution_id):
    p = db.session.get(Precaution, precaution_id)
    if not p:
        flash("Not found.", "error")
        return redirect(url_for("admin.precautions"))
    db.session.delete(p)
    db.session.commit()
    flash("Precaution removed.", "info")
    return redirect(url_for("admin.precautions"))


@bp.route("/medicines", methods=["GET", "POST"])
@admin_only
def medicines():
    if request.method == "POST":
        disease_id = request.form.get("disease_id", type=int)
        name = (request.form.get("name") or "").strip()
        details = (request.form.get("details") or "").strip()
        if not disease_id or not name:
            flash("Disease and medicine name are required.", "error")
            return redirect(url_for("admin.medicines"))
        m = MedicineSuggestion(disease_id=disease_id, name=name, details=details)
        db.session.add(m)
        db.session.commit()
        flash("Medicine suggestion added.", "success")
        return redirect(url_for("admin.medicines"))
    diseases = Disease.query.order_by(Disease.name.asc()).all()
    rows = MedicineSuggestion.query.order_by(
        MedicineSuggestion.disease_id, MedicineSuggestion.sort_order
    ).all()
    return render_template("admin/medicines.html", diseases=diseases, medicines=rows)


@bp.route("/medicines/<int:medicine_id>/edit", methods=["POST"])
@admin_only
def medicine_edit(medicine_id):
    m = db.session.get(MedicineSuggestion, medicine_id)
    if not m:
        flash("Not found.", "error")
        return redirect(url_for("admin.medicines"))
    name = (request.form.get("name") or "").strip()
    details = (request.form.get("details") or "").strip()
    if not name:
        flash("Name cannot be empty.", "error")
        return redirect(url_for("admin.medicines"))
    m.name = name
    m.details = details
    db.session.commit()
    flash("Medicine updated.", "success")
    return redirect(url_for("admin.medicines"))


@bp.route("/medicines/<int:medicine_id>/delete", methods=["POST"])
@admin_only
def medicine_delete(medicine_id):
    m = db.session.get(MedicineSuggestion, medicine_id)
    if not m:
        flash("Not found.", "error")
        return redirect(url_for("admin.medicines"))
    db.session.delete(m)
    db.session.commit()
    flash("Medicine suggestion removed.", "info")
    return redirect(url_for("admin.medicines"))


def _parse_class_labels_from_upload() -> tuple[list[str] | None, str | None]:
    """
    Optional labels from file upload or textarea (JSON array of strings).
    Returns (labels, error_message).
    """
    labels_file = request.files.get("labels_file")
    if labels_file and labels_file.filename:
        try:
            raw = labels_file.read()
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, list) or not data:
                return None, "Label file must be a non-empty JSON array."
            if not all(isinstance(x, str) and x.strip() for x in data):
                return None, "Each class label must be a non-empty string."
            if len(data) > 256:
                return None, "Too many classes (max 256)."
            return [x.strip() for x in data], None
        except json.JSONDecodeError:
            return None, "Label file is not valid JSON."
        except UnicodeDecodeError:
            return None, "Label file must be UTF-8 JSON."

    raw_text = (request.form.get("labels_json") or "").strip()
    if raw_text:
        try:
            data = json.loads(raw_text)
            if not isinstance(data, list) or not data:
                return None, "Labels must be a non-empty JSON array."
            if not all(isinstance(x, str) and x.strip() for x in data):
                return None, "Each class label must be a non-empty string."
            if len(data) > 256:
                return None, "Too many classes (max 256)."
            return [x.strip() for x in data], None
        except json.JSONDecodeError:
            return None, "Labels field is not valid JSON (use e.g. [\"Class0\", \"Class1\", ...])."

    return None, None


@bp.route("/model", methods=["GET", "POST"])
@admin_only
def model_manage():
    if request.method == "POST":
        f = request.files.get("model")
        if not f or f.filename == "":
            flash("Please choose a .keras or .h5 file.", "error")
            return redirect(url_for("admin.model_manage"))
        ext = f.filename.rsplit(".", 1)[-1].lower()
        if ext not in {"keras", "h5"}:
            flash("Only .keras or .h5 models are accepted.", "error")
            return redirect(url_for("admin.model_manage"))

        custom_labels, parse_err = _parse_class_labels_from_upload()
        if parse_err:
            flash(parse_err, "error")
            return redirect(url_for("admin.model_manage"))

        input_scale = request.form.get("input_scale", "pixel255")
        if input_scale not in ("pixel255", "unit"):
            input_scale = "pixel255"

        fname = f"{uuid.uuid4().hex}.{ext}"
        dest = os.path.join(current_app.config["MODEL_FOLDER"], fname)
        f.save(dest)

        num_out, probe_err = probe_model_output_size(dest, input_scale=input_scale)
        if probe_err:
            try:
                os.remove(dest)
            except OSError:
                pass
            flash(f"Model validation failed: {probe_err}", "error")
            return redirect(url_for("admin.model_manage"))

        if custom_labels is not None:
            if len(custom_labels) != num_out:
                try:
                    os.remove(dest)
                except OSError:
                    pass
                flash(
                    f"Label list has {len(custom_labels)} entries but the model has "
                    f"{num_out} outputs. Fix the JSON or remove it to use auto labels.",
                    "error",
                )
                return redirect(url_for("admin.model_manage"))
            labels = custom_labels
        else:
            db_labels = [
                d.name
                for d in Disease.query.order_by(
                    Disease.sort_order.asc(), Disease.id.asc()
                ).all()
            ]
            if len(db_labels) == num_out:
                labels = db_labels
            elif not db_labels:
                labels = [f"Class {i}" for i in range(num_out)]
                flash(
                    f"No diseases in database — using placeholder names "
                    f"Class 0 … Class {num_out - 1}. Add diseases or a JSON label list later.",
                    "warning",
                )
            else:
                labels = [f"Class {i}" for i in range(num_out)]
                flash(
                    f"Pretrained model has {num_out} outputs; your database has "
                    f"{len(db_labels)} diseases. Using placeholders Class 0 … Class {num_out - 1}. "
                    f"Optional: upload class_labels.json with real names (same order as training).",
                    "warning",
                )
        for existing in ModelArtifact.query.all():
            existing.is_active = False
        art = ModelArtifact(
            filename=fname,
            is_active=True,
            class_labels_json=json.dumps(labels),
            input_scale=input_scale,
        )
        db.session.add(art)
        db.session.commit()
        flash("Model activated successfully.", "success")
        return redirect(url_for("admin.model_manage"))
    artifacts = ModelArtifact.query.order_by(ModelArtifact.id.desc()).all()
    active = ModelArtifact.query.filter_by(is_active=True).first()
    return render_template("admin/model.html", artifacts=artifacts, active=active)


@bp.route("/dataset", methods=["GET", "POST"])
@admin_only
def dataset():
    if request.method == "POST":
        for key, val in request.form.items():
            if key.startswith("order_"):
                did = int(key.replace("order_", ""))
                d = db.session.get(Disease, did)
                if d:
                    try:
                        d.sort_order = int(val)
                    except ValueError:
                        pass
        db.session.commit()
        active_art = ModelArtifact.query.filter_by(is_active=True).first()
        if active_art:
            active_art.class_labels_json = json.dumps(
                [
                    x.name
                    for x in Disease.query.order_by(
                        Disease.sort_order.asc(), Disease.id.asc()
                    ).all()
                ]
            )
            db.session.commit()
        flash("Class order updated and synced to the active model mapping.", "success")
        return redirect(url_for("admin.dataset"))
    rows = Disease.query.order_by(Disease.sort_order.asc(), Disease.id.asc()).all()
    return render_template("admin/dataset.html", diseases=rows)


@bp.route("/images")
@admin_only
def images():
    preds = Prediction.query.order_by(Prediction.created_at.desc()).limit(300).all()
    users = {u.id: u for u in User.query.all()}
    return render_template("admin/images.html", predictions=preds, users=users)


@bp.route("/images/delete", methods=["POST"])
@admin_only
def image_delete():
    rel = (request.form.get("image_path") or "").strip()
    if not rel or ".." in rel:
        flash("Invalid path.", "error")
        return redirect(url_for("admin.images"))
    preds = Prediction.query.filter_by(image_path=rel).all()
    base = current_app.config["UPLOAD_FOLDER"]
    path = os.path.join(base, rel)
    for p in preds:
        db.session.delete(p)
    db.session.commit()
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass
    flash("Image and linked prediction rows removed.", "info")
    return redirect(url_for("admin.images"))


@bp.route("/monitoring")
@admin_only
def monitoring():
    rows = Prediction.query.all()
    by_disease = Counter(p.disease_name for p in rows)
    recent = sorted(rows, key=lambda x: x.created_at, reverse=True)[:40]
    users = {u.id: u for u in User.query.all()}
    by_user = Counter(p.user_id for p in rows)
    user_rows = [
        {"user": users.get(uid), "count": cnt}
        for uid, cnt in by_user.most_common(15)
    ]
    return render_template(
        "admin/monitoring.html",
        by_disease=by_disease.most_common(),
        recent=recent,
        user_rows=user_rows,
        users=users,
    )


@bp.route("/profile", methods=["GET", "POST"])
@admin_only
def profile():
    aid = session["admin_id"]
    user = db.session.get(User, aid)
    if request.method == "POST":
        action = request.form.get("action")
        if action == "profile":
            full_name = (request.form.get("full_name") or "").strip()
            email = (request.form.get("email") or "").strip().lower()
            username = (request.form.get("username") or "").strip()
            if not all([full_name, email, username]):
                flash("All fields are required.", "error")
                return redirect(url_for("admin.profile"))
            dup = User.query.filter(
                User.id != aid, (User.email == email) | (User.username == username)
            ).first()
            if dup:
                flash("Email or username already in use.", "error")
                return redirect(url_for("admin.profile"))
            user.full_name = full_name
            user.email = email
            user.username = username
            session["admin_username"] = username
            db.session.commit()
            flash("Administrator profile updated.", "success")
        elif action == "password":
            old = request.form.get("old_password") or ""
            new = request.form.get("new_password") or ""
            confirm = request.form.get("confirm_password") or ""
            if not user.check_password(old):
                flash("Current password is incorrect.", "error")
            elif len(new) < 8:
                flash("New password must be at least 8 characters.", "error")
            elif new != confirm:
                flash("Confirmation does not match.", "error")
            else:
                user.set_password(new)
                db.session.commit()
                flash("Password updated.", "success")
        return redirect(url_for("admin.profile"))
    return render_template("admin/profile.html", user=user)


@bp.route("/maintenance", methods=["GET", "POST"])
@admin_only
def maintenance():
    if request.method == "POST":
        scope = request.form.get("scope")
        if scope == "predictions":
            preds = Prediction.query.all()
            base = current_app.config["UPLOAD_FOLDER"]
            for p in preds:
                path = os.path.join(base, p.image_path)
                try:
                    if os.path.isfile(path):
                        os.remove(path)
                except OSError:
                    pass
            Prediction.query.delete()
            db.session.commit()
            flash("All prediction records cleared.", "info")
        elif scope == "precautions":
            Precaution.query.delete()
            db.session.commit()
            flash("All precaution rows removed.", "info")
        elif scope == "medicines":
            MedicineSuggestion.query.delete()
            db.session.commit()
            flash("All medicine suggestions removed.", "info")
        return redirect(url_for("admin.maintenance"))
    return render_template("admin/maintenance.html")
