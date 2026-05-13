"""
Populate the database with an administrator, a demo user, disease catalog,
precautions, medicines, and sample prediction history (7–8 records).

Usage (from project root):
  python seed.py
Then generate the demo TensorFlow model file:
  python create_model.py

Default credentials after seed:
  User:  demo_user / UserPass123
  Admin: admin / AdminPass123
"""
import os
import uuid

from PIL import Image

from app import create_app
from app.extensions import db
from app.models import (
    Disease,
    MedicineSuggestion,
    Prediction,
    Precaution,
    User,
)


def _ensure_image(upload_root: str, user_id: int, color: tuple[int, int, int]) -> str:
    uid = str(user_id)
    folder = os.path.join(upload_root, uid)
    os.makedirs(folder, exist_ok=True)
    name = f"{uuid.uuid4().hex}.jpg"
    path = os.path.join(folder, name)
    img = Image.new("RGB", (320, 240), color)
    img.save(path, quality=90)
    return f"{uid}/{name}".replace("\\", "/")


def seed():
    app = create_app()
    with app.app_context():
        upload_root = app.config["UPLOAD_FOLDER"]
        os.makedirs(upload_root, exist_ok=True)

        if User.query.filter_by(username="admin").first():
            print("Database already seeded (admin exists). Skipping.")
            return

        admin = User(
            full_name="System Administrator",
            email="admin@skinlabs.demo",
            username="admin",
            is_admin=True,
        )
        admin.set_password("AdminPass123")

        demo = User(
            full_name="Demo Patient",
            email="demo.user@skinlabs.demo",
            username="demo_user",
            is_admin=False,
        )
        demo.set_password("UserPass123")

        db.session.add_all([admin, demo])
        db.session.commit()

        catalog = [
            {
                "name": "Eczema",
                "precautions": [
                    "Keep skin clean and dry; pat dry gently after washing.",
                    "Avoid scratching; trim nails and consider cotton gloves at night.",
                    "Use fragrance-free moisturizers after short lukewarm showers.",
                ],
                "medicines": [
                    ("Low-potency topical corticosteroid", "As directed by a clinician for flare control."),
                    ("Petrolatum-based emollient", "Apply liberally to maintain barrier function."),
                ],
            },
            {
                "name": "Melanoma",
                "precautions": [
                    "Avoid direct sunlight during peak hours; use broad-spectrum SPF 50+.",
                    "Monitor lesions for asymmetry, border changes, color variation, and growth.",
                    "Seek urgent dermatology review for changing moles or non-healing spots.",
                ],
                "medicines": [
                    ("Prescription therapy per oncology/dermatology plan", "Not for self-selection; follow specialist guidance."),
                    ("Sunscreen (zinc/titanium-based)", "Daily photoprotection as adjunct care."),
                ],
            },
            {
                "name": "Atopic Dermatitis",
                "precautions": [
                    "Identify and reduce triggers such as harsh soaps, wool, and stress.",
                    "Maintain cool ambient temperatures to reduce itching.",
                    "Use hypoallergenic laundry detergent; double-rinse clothing.",
                ],
                "medicines": [
                    ("Topical calcineurin inhibitor", "Non-steroid option for sensitive areas—prescription only."),
                    ("Antihistamine (sedating) at night", "May reduce scratch–sleep disruption per clinician advice."),
                ],
            },
            {
                "name": "Basal Cell Carcinoma",
                "precautions": [
                    "Protect treated areas from sun during healing.",
                    "Avoid tanning beds entirely.",
                    "Perform regular skin self-exams and annual professional skin checks.",
                ],
                "medicines": [
                    ("Imiquimod or 5-FU topical", "For superficial lesions per dermatologist protocol."),
                    ("Post-procedure petrolatum", "Support wound care after surgical or destructive therapy."),
                ],
            },
            {
                "name": "Melanocytic Nevi",
                "precautions": [
                    "Photograph stable moles for baseline comparison.",
                    "Avoid trauma to raised nevi (jewelry, shaving irritation).",
                    "Report rapid changes in size, shape, or symptoms.",
                ],
                "medicines": [
                    ("No routine medicine required for benign nevi", "Cosmetic removal only if clinically appropriate."),
                    ("SPF 50 sunscreen", "Daily protection to reduce UV-induced changes."),
                ],
            },
            {
                "name": "Psoriasis",
                "precautions": [
                    "Moisturize daily; limit hot showers that strip skin oils.",
                    "Manage stress and maintain healthy weight to reduce flares.",
                    "Avoid skin injury (Koebner phenomenon) when possible.",
                ],
                "medicines": [
                    ("Vitamin D analog cream", "First-line topical for plaque psoriasis."),
                    ("Coal tar or salicylic acid preparations", "Adjunct scale reduction per tolerability."),
                ],
            },
            {
                "name": "Seborrheic Keratoses",
                "precautions": [
                    "Do not attempt to scrape or freeze lesions at home.",
                    "Differentiate from melanoma with professional dermoscopy if uncertain.",
                    "Keep lesions clean if they catch on clothing.",
                ],
                "medicines": [
                    ("Cryotherapy or curettage", "In-office removal if irritated or cosmetically bothersome."),
                    ("Emollient", "Reduce itching if surface is dry."),
                ],
            },
            {
                "name": "Tinea Corporis",
                "precautions": [
                    "Keep affected areas dry; change socks/undergarments daily.",
                    "Do not share towels, razors, or athletic gear.",
                    "Wash clothing and bedding in hot water to reduce fungal load.",
                ],
                "medicines": [
                    ("Topical antifungal (terbinafine or azole)", "Apply to margins of rash for 2–4 weeks."),
                    ("Antifungal powder in shoes", "If foot involvement or recurrence risk."),
                ],
            },
        ]

        diseases = []
        for i, row in enumerate(catalog):
            d = Disease(name=row["name"], sort_order=i)
            db.session.add(d)
            diseases.append(d)
        db.session.commit()

        for d, row in zip(diseases, catalog):
            for j, text in enumerate(row["precautions"]):
                db.session.add(Precaution(disease_id=d.id, content=text, sort_order=j))
            for j, (name, det) in enumerate(row["medicines"]):
                db.session.add(
                    MedicineSuggestion(
                        disease_id=d.id, name=name, details=det, sort_order=j
                    )
                )
        db.session.commit()

        colors = [
            (210, 180, 160),
            (190, 150, 130),
            (230, 210, 200),
            (200, 170, 150),
            (220, 200, 185),
            (205, 175, 155),
            (215, 190, 175),
            (198, 168, 148),
        ]
        confidences = [0.92, 0.88, 0.81, 0.79, 0.76, 0.74, 0.71, 0.69]
        for i, d in enumerate(diseases):
            rel = _ensure_image(upload_root, demo.id, colors[i % len(colors)])
            p = Prediction(
                user_id=demo.id,
                image_path=rel,
                disease_name=d.name,
                confidence=confidences[i % len(confidences)],
            )
            db.session.add(p)
        db.session.commit()

        print("Seed complete.")
        print("  User login:  demo_user / UserPass123")
        print("  Admin login: admin / AdminPass123 (use /auth/admin/login)")
        print("Next: python create_model.py")


if __name__ == "__main__":
    seed()
