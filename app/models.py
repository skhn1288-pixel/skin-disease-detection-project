from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    phone = db.Column(db.String(32), nullable=True)
    organization = db.Column(db.String(120), nullable=True)
    country = db.Column(db.String(80), nullable=True)

    predictions = db.relationship(
        "Prediction", backref="user", lazy="dynamic", cascade="all, delete-orphan"
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


class Disease(db.Model):
    __tablename__ = "diseases"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(250), unique=True, nullable=False)
    sort_order = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    penyebab = db.Column(db.Text, nullable=True)
    pengobatan = db.Column(db.Text, nullable=True)

    precautions = db.relationship(
        "Precaution", backref="disease", lazy="dynamic", cascade="all, delete-orphan"
    )
    medicines = db.relationship(
        "MedicineSuggestion",
        backref="disease",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )


class Precaution(db.Model):
    __tablename__ = "precautions"

    id = db.Column(db.Integer, primary_key=True)
    disease_id = db.Column(db.Integer, db.ForeignKey("diseases.id"), nullable=False)
    content = db.Column(db.Text, nullable=False)
    sort_order = db.Column(db.Integer, default=0, nullable=False)


class MedicineSuggestion(db.Model):
    __tablename__ = "medicine_suggestions"

    id = db.Column(db.Integer, primary_key=True)
    disease_id = db.Column(db.Integer, db.ForeignKey("diseases.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    details = db.Column(db.String(500), default="")
    sort_order = db.Column(db.Integer, default=0, nullable=False)


class Prediction(db.Model):
    __tablename__ = "predictions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    image_path = db.Column(db.String(500), nullable=False)
    disease_name = db.Column(db.String(250), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=True)
    user_notes = db.Column(db.Text, nullable=True)
    updated_at = db.Column(db.DateTime, nullable=True, onupdate=utcnow)
    gradcam_path = db.Column(db.String(500), nullable=True)


class ModelArtifact(db.Model):
    __tablename__ = "model_artifacts"

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=False, nullable=False)
    class_labels_json = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    # pixel255 = inputs 0–255 (internal Rescaling in graph). unit = divide by 255 before model (typical .h5).
    input_scale = db.Column(db.String(20), nullable=False, default="pixel255")
