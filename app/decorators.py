from functools import wraps

from flask import abort, redirect, request, session, url_for

from app.extensions import db
from app.models import Prediction, User


def user_only(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        uid = session.get("user_id")
        if not uid:
            return redirect(url_for("auth.login", next=request.path))
        user = db.session.get(User, uid)
        if not user or user.is_admin:
            abort(403)
        return f(*args, **kwargs)

    return wrapped


def admin_only(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        aid = session.get("admin_id")
        if not aid:
            return redirect(url_for("auth.admin_login", next=request.path))
        user = db.session.get(User, aid)
        if not user or not user.is_admin:
            session.pop("admin_id", None)
            session.pop("admin_username", None)
            return redirect(url_for("auth.admin_login"))
        return f(*args, **kwargs)

    return wrapped


def ensure_prediction_owner(prediction_id: int, user_id: int) -> Prediction:
    p = db.session.get(Prediction, prediction_id)
    if not p or p.user_id != user_id:
        abort(404)
    return p
