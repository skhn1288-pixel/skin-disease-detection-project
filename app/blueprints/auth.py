from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.extensions import db
from app.models import User

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("user.dashboard"))
    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""

        if not all([full_name, email, username, password, confirm]):
            flash("Please fill in all fields.", "error")
            return render_template("auth/register.html")

        if User.query.filter((User.email == email) | (User.username == username)).first():
            flash("An account with this email or username already exists.", "error")
            return render_template("auth/register.html")

        if password != confirm:
            flash("Password and confirmation do not match.", "error")
            return render_template("auth/register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return render_template("auth/register.html")

        user = User(
            full_name=full_name,
            email=email,
            username=username,
            is_admin=False,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful. You can sign in now.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("user.dashboard"))
    if request.method == "POST":
        identifier = (request.form.get("identifier") or "").strip()
        password = request.form.get("password") or ""
        if not identifier or not password:
            flash("Please enter your email or username and password.", "error")
            return render_template("auth/login.html")

        user = User.query.filter(
            (User.email == identifier.lower()) | (User.username == identifier)
        ).first()
        if not user or not user.check_password(password):
            flash("Invalid email/username or password.", "error")
            return render_template("auth/login.html")
        if user.is_admin:
            flash("Please use the administrator sign-in page.", "error")
            return render_template("auth/login.html")

        session["user_id"] = user.id
        session["username"] = user.username
        session.pop("admin_id", None)
        session.pop("admin_username", None)
        nxt = request.form.get("next") or request.args.get("next") or url_for("user.dashboard")
        if not isinstance(nxt, str) or not nxt.startswith("/"):
            nxt = url_for("user.dashboard")
        return redirect(nxt)

    return render_template("auth/login.html", next=request.args.get("next") or "")


@bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if session.get("admin_id"):
        return redirect(url_for("admin.dashboard"))
    if request.method == "POST":
        identifier = (request.form.get("identifier") or "").strip()
        password = request.form.get("password") or ""
        if not identifier or not password:
            flash("Please enter administrator credentials.", "error")
            return render_template("auth/admin_login.html")

        user = User.query.filter(
            (User.email == identifier.lower()) | (User.username == identifier)
        ).first()
        if not user or not user.check_password(password) or not user.is_admin:
            flash("Invalid administrator credentials.", "error")
            return render_template("auth/admin_login.html")

        session["admin_id"] = user.id
        session["admin_username"] = user.username
        session.pop("user_id", None)
        session.pop("username", None)
        nxt = request.form.get("next") or request.args.get("next") or url_for("admin.dashboard")
        if not isinstance(nxt, str) or not nxt.startswith("/"):
            nxt = url_for("admin.dashboard")
        return redirect(nxt)

    return render_template("auth/admin_login.html", next=request.args.get("next") or "")


@bp.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("username", None)
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/admin/logout")
def admin_logout():
    session.pop("admin_id", None)
    session.pop("admin_username", None)
    flash("Administrator session ended.", "info")
    return redirect(url_for("auth.admin_login"))
