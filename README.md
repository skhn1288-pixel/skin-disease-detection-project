# DermaSense — Skin Disease Detection (Flask + TensorFlow)

Clinical-style web application for **skin image upload**, **CNN inference** (TensorFlow/Keras), and **per-user prediction history** with an **admin console** for users, diseases, models, and content. The stack is suited for academic demos, capstone projects, and pilot deployments (not a regulated medical device).

---

## Technology Stack

| Layer | Technology |
|--------|------------|
| Backend | Python 3, **Flask 3** |
| ORM / DB | **Flask-SQLAlchemy**, **SQLite** |
| ML | **TensorFlow 2.16** / Keras (`.keras`, `.h5`) |
| Auth | Werkzeug password hashing, **Flask sessions** (separate user vs admin session) |
| Frontend | Jinja2 templates, HTML/CSS/JS |
| Optional | **OpenCV (headless)** for Grad-CAM overlays; **h5py** for HDF5 models |

---

## Database

- **Engine:** **SQLite** (file-based, no separate DB server).
- **Default path:** `instance/skin_app.db` (created on first run with `db.create_all()`).
- **Override:** set environment variable `DATABASE_URL` (e.g. for PostgreSQL in production).

### Main tables (conceptual)

- **users** — accounts (`full_name`, `email`, `username`, `password_hash`, `is_admin`, optional `phone`, `organization`, `country`).
- **diseases** — catalog (`name`, `sort_order`, optional `penyebab`, `pengobatan` for DermNet-style copy).
- **precautions** / **medicine_suggestions** — text linked to a disease.
- **predictions** — per-user records (`image_path`, `disease_name`, `confidence`, timestamps, optional `title`, `user_notes`, optional `gradcam_path`).
- **model_artifacts** — active/replaced model files (`filename`, `class_labels_json`, `input_scale`, `is_active`).

Lightweight **SQLite migrations** add new columns on existing DBs (`app/db_migrate.py`).

---

## Pre-trained Model (`model.h5`) — DermNet Workflow

The project supports a **24-class** pretrained Keras/TensorFlow model in **HDF5** (`.h5`) form, aligned with **DermNet-style** class names (see `dermnet_class_labels.json` in the project root).

| Item | Detail |
|------|--------|
| **File** | `model.h5` (place in project root or upload via Admin → Model) |
| **Input size** | **224 × 224** RGB |
| **Preprocessing** | Typically **divide pixel values by 255** → range **[0, 1]** (select **“Scale to 0–1 (divide by 255)”** in Admin → Model when activating this artifact). |
| **Output** | **24** softmax probabilities; index `i` maps to label `i` in `dermnet_class_labels.json` (order must match training). |
| **Loading** | `load_model(..., compile=False)` with fallback for `GlorotUniform` if needed. |
| **Grad-CAM** | Optional heatmap saved beside the user upload when OpenCV is installed. |

**Label file:** `dermnet_class_labels.json` — upload together with `model.h5` in **Admin → Model** so class names match the network (avoid generic “Class 0 … Class 23” placeholders).

**Indonesian clinical blurbs:** run `python scripts/import_dermnet_catalog.py` to populate **`penyebab`** and **`pengobatan`** from `app/data/dermnet_info.py` for all 24 names (requires `dermnet_class_labels.json`).

**Demo / fallback model:** `python create_model.py` builds `instance/models/skin_model.keras` (small CNN) for end-to-end testing without `model.h5`; use **0–255** input mode for that artifact.

---

## User Features (Patient / Member Console)

- **Registration / login** — email or username; hashed passwords; validation for duplicates and password confirmation.
- **Session auth** — stays logged in until logout; user routes blocked when not authenticated.
- **Dashboard** — welcome, analysis counts, metrics, recent predictions.
- **Profile** — edit name, email, username, optional phone/organization/country; change password.
- **Image upload** — JPG/JPEG/PNG, size limits (default **8 MB** per image via `MAX_IMAGE_UPLOAD_MB`); preview; invalid files rejected.
- **Inference** — resize/normalize per **active model** settings; softmax prediction + confidence.
- **Results** — predicted label, confidence, precautions/medicines when disease rows exist, optional **penyebab/pengobatan**, optional **Grad-CAM** image.
- **Case CRUD** — optional case title and private notes; delete own predictions (with confirmation); search/filter history.
- **Reports** — printable HTML + download; includes user and prediction metadata where configured.
- **Access control** — users only see their own uploads, history, and profile.

---

## Admin Features (Operations Console)

- **Separate admin login** — only `is_admin` users; distinct session from normal users.
- **Dashboard** — aggregate stats, recent predictions, activity-style feed.
- **Users** — list, search, view, delete (and related prediction cleanup / files as implemented).
- **Predictions / images** — global log; delete records; review uploaded images.
- **Diseases** — CRUD; **class order** screen for model index alignment.
- **Precautions & medicines** — CRUD per disease.
- **Model management** — upload **`.keras`** or **`.h5`** (large uploads: `MAX_UPLOAD_MB`, default 512 MB); optional **`class_labels.json`** or pasted JSON; **input preprocessing** mode (`pixel255` vs `unit`); validation before activation.
- **Monitoring** — disease histograms, recent logs, per-user activity summaries.
- **Maintenance** — bulk clears (predictions, precautions, medicines) for demos.
- **Admin profile** — update identity and password.

---

## Project Layout (high level)

```
├── app/                    # Flask application package
│   ├── blueprints/         # main, auth, user, admin
│   ├── services/         # predictor, image_util, gradcam
│   ├── templates/        # Jinja HTML
│   ├── static/           # CSS
│   ├── data/             # dermnet_info.py (catalog text)
│   └── models.py         # SQLAlchemy models
├── instance/              # SQLite DB, uploaded model files (gitignored typical)
├── uploads/               # User-uploaded images (per user id)
├── scripts/               # train_skin_model.py, import_dermnet_catalog.py
├── config.py
├── run.py                 # python run.py
├── seed.py                # demo data + demo user/admin
├── create_model.py        # generates demo skin_model.keras
├── dermnet_class_labels.json
├── model.h5               # your pretrained file (optional; can upload via admin only)
├── requirements.txt
└── README.md
```

---

## How to Run

### 1. Clone / open the project

```bash
cd "path/to/Skin Disease Detection using machine learning and tensorflow"
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Initialize demo data (optional)

```bash
python seed.py
python create_model.py
```

### 5. Import DermNet catalog (optional, for 24 classes + ID text)

```bash
python scripts/import_dermnet_catalog.py
```

### 6. Start the server

```bash
python run.py
```

Open **http://127.0.0.1:5000/**

### 7. Activate `model.h5` (recommended path)

1. Sign in as **admin** (see credentials below).  
2. Go to **Admin → Model**.  
3. Upload **`model.h5`**, attach **`dermnet_class_labels.json`**, choose **Scale to 0–1 (divide by 255)**.  
4. Submit **Validate & activate**.

---

## Default Credentials (after `python seed.py`)

| Role | Username | Password | URL |
|------|-----------|----------|-----|
| **Demo user** | `demo_user` | `UserPass123` | `/auth/login` |
| **Administrator** | `admin` | `AdminPass123` | `/auth/admin/login` |

Change these immediately in any shared or production environment. Set a strong **`SECRET_KEY`** environment variable for production.

---

## Environment Variables (optional)

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | Flask session signing (required strong value in production). |
| `DATABASE_URL` | Replace default SQLite URI if using another DB. |
| `MAX_UPLOAD_MB` | Max HTTP body size for model upload (default **512**). |
| `MAX_IMAGE_UPLOAD_MB` | Max size enforced for **skin image** uploads (default **8**). |

---

## Training Your Own Model (optional)

See **`scripts/train_skin_model.py`** — Kaggle-style folder-per-class layout; exports `.keras` / `.h5` and `class_labels.json`. Example:

```bash
python scripts/train_skin_model.py --data_dir "C:\path\to\IMG_CLASSES" --epochs 15 --export both
```

---

## Security & Disclaimer

- Passwords are **hashed**; never commit real production secrets or real patient data.
- This software is for **education and decision support** only; it is **not** a substitute for professional medical diagnosis or regulatory-cleared devices.
- Use **HTTPS** and harden `SECRET_KEY`, upload limits, and reverse-proxy body sizes in production.

---

## License / Attribution

Use and attribution per your institution’s requirements. If you use the **DermNet-oriented** class list and Indonesian descriptions, cite your data and model sources appropriately in project documentation.
