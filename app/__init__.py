import os

from flask import Flask

from config import Config, INSTANCE_DIR, UPLOAD_FOLDER, MODEL_FOLDER
from app.extensions import db


def create_app(config_class=Config):
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(config_class)

    os.makedirs(INSTANCE_DIR, exist_ok=True)
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(MODEL_FOLDER, exist_ok=True)

    db.init_app(app)

    from app.blueprints.main import bp as main_bp
    from app.blueprints.auth import bp as auth_bp
    from app.blueprints.user import bp as user_bp
    from app.blueprints.admin import bp as admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(user_bp, url_prefix="/app")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    with app.app_context():
        db.create_all()
        from app.db_migrate import apply_sqlite_migrations

        try:
            apply_sqlite_migrations()
        except Exception as exc:
            app.logger.warning("SQLite migration skipped or failed: %s", exc)

    from flask import render_template

    @app.errorhandler(403)
    def forbidden_page(_exc):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found_page(_exc):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def request_too_large(_exc):
        max_mb = app.config.get("MAX_CONTENT_LENGTH", 0) // (1024 * 1024)
        return render_template("errors/413.html", max_upload_mb=max_mb), 413

    from flask import abort, send_from_directory, session

    @app.route("/uploads/<path:rel>")
    def uploaded_media(rel):
        if ".." in rel or rel.startswith("/"):
            abort(404)
        parts = rel.replace("\\", "/").split("/")
        if len(parts) != 2 or not parts[0].isdigit():
            abort(404)
        owner_id = int(parts[0])
        uid = session.get("user_id")
        aid = session.get("admin_id")
        if aid:
            return send_from_directory(app.config["UPLOAD_FOLDER"], rel)
        if uid != owner_id:
            abort(403)
        return send_from_directory(app.config["UPLOAD_FOLDER"], rel)

    return app
