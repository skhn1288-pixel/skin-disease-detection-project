import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
MODEL_FOLDER = os.path.join(INSTANCE_DIR, "models")
DEFAULT_MODEL_FILENAME = "skin_model.keras"

# Skin images: enforce smaller size in the user upload route. Model uploads (.keras/.h5) need a much higher cap.
_MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "512"))
_MAX_IMAGE_MB = int(os.environ.get("MAX_IMAGE_UPLOAD_MB", "8"))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-change-me-in-production-skin-app")
    DEFAULT_MODEL_FILENAME = DEFAULT_MODEL_FILENAME
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(INSTANCE_DIR, 'skin_app.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Whole-request limit (admin model files can be 50–300+ MB). Override: set MAX_UPLOAD_MB in environment.
    MAX_CONTENT_LENGTH = max(1, _MAX_UPLOAD_MB) * 1024 * 1024
    MAX_IMAGE_UPLOAD_BYTES = max(1, _MAX_IMAGE_MB) * 1024 * 1024
    UPLOAD_FOLDER = UPLOAD_FOLDER
    MODEL_FOLDER = MODEL_FOLDER
    MODEL_INPUT_SIZE = (224, 224)
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg"}
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
