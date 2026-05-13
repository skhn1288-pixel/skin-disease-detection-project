import io
import os
import uuid

from PIL import Image
from werkzeug.utils import secure_filename

from flask import current_app


def allowed_file(filename: str) -> bool:
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]
    )


def save_user_image(file_storage, user_id: int) -> tuple[str | None, str | None]:
    if not file_storage or file_storage.filename == "":
        return None, "No file selected."
    if not allowed_file(file_storage.filename):
        return None, "Invalid format. Use JPG, JPEG, or PNG."
    ext = secure_filename(file_storage.filename).rsplit(".", 1)[-1].lower()
    unique = f"{uuid.uuid4().hex}.{ext}"
    user_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], str(user_id))
    os.makedirs(user_dir, exist_ok=True)
    path = os.path.join(user_dir, unique)
    try:
        raw = file_storage.read()
        im = Image.open(io.BytesIO(raw))
        im.load()
        im = im.convert("RGB")
        im.save(path, quality=92)
    except Exception:
        return None, "The file could not be read as a valid image."

    rel = os.path.join(str(user_id), unique).replace("\\", "/")
    return rel, None


def load_image_for_model(abs_path: str, input_scale: str = "pixel255"):
    """
    input_scale:
      pixel255 — float32 in [0, 255] (model has internal Rescaling / MobileNet-style).
      unit     — divide by 255 to [0, 1] (typical pretrained .h5 / DermNet pipelines).
    """
    from tensorflow.keras.preprocessing import image as keras_image
    import numpy as np

    size = current_app.config["MODEL_INPUT_SIZE"]
    try:
        img = keras_image.load_img(abs_path, target_size=size)
        arr = keras_image.img_to_array(img)
        arr = np.expand_dims(arr, axis=0).astype("float32")
        if input_scale == "unit":
            arr = arr / 255.0
        return arr, None
    except Exception as exc:
        return None, f"Preprocessing failed: {exc}"
