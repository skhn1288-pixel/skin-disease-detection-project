import json
import os

from flask import current_app

from app.extensions import db
from app.models import Disease, ModelArtifact


def get_active_artifact() -> ModelArtifact | None:
    return ModelArtifact.query.filter_by(is_active=True).order_by(ModelArtifact.id.desc()).first()


def _artifact_input_scale(artifact: ModelArtifact | None) -> str:
    if artifact is None:
        return "pixel255"
    scale = getattr(artifact, "input_scale", None) or "pixel255"
    return scale if scale in ("pixel255", "unit") else "pixel255"


def ordered_class_labels() -> list[str]:
    artifact = get_active_artifact()
    if artifact:
        try:
            return json.loads(artifact.class_labels_json)
        except json.JSONDecodeError:
            pass
    diseases = Disease.query.order_by(Disease.sort_order.asc(), Disease.id.asc()).all()
    return [d.name for d in diseases]


def load_keras_model(model_path: str):
    """Load .keras / .h5 with compile=False (matches common pretrained exports)."""
    import tensorflow as tf

    try:
        return tf.keras.models.load_model(model_path, compile=False)
    except Exception:
        return tf.keras.models.load_model(
            model_path,
            compile=False,
            custom_objects={"GlorotUniform": tf.keras.initializers.GlorotUniform},
        )


def predict_image(
    abs_path: str, user_id: int | None = None
) -> tuple[str | None, float | None, str | None, str | None]:
    """
    Returns (label, confidence, error_message, gradcam_relative_path_or_none).
    """
    labels = ordered_class_labels()
    if not labels:
        return None, None, "No disease categories configured. Ask an administrator.", None

    artifact = get_active_artifact()
    model_folder = current_app.config["MODEL_FOLDER"]
    if artifact:
        model_path = os.path.join(model_folder, artifact.filename)
    else:
        model_path = os.path.join(
            model_folder, current_app.config.get("DEFAULT_MODEL_FILENAME", "skin_model.keras")
        )

    if not os.path.isfile(model_path):
        return None, None, (
            "The trained model file is not available on the server. "
            "An administrator must upload or restore the model."
        ), None

    try:
        import tensorflow as tf
    except ImportError:
        return None, None, "TensorFlow is not installed in this environment.", None

    try:
        model = load_keras_model(model_path)
    except Exception as exc:
        return None, None, f"Could not load the model file: {exc}", None

    input_scale = _artifact_input_scale(artifact)
    from app.services.image_util import load_image_for_model

    import numpy as np

    batch, err = load_image_for_model(abs_path, input_scale=input_scale)
    if err:
        return None, None, err, None

    try:
        preds = model.predict(batch, verbose=0)
        if isinstance(preds, list):
            preds = preds[-1]
        preds = np.asarray(preds)
        if preds.ndim > 2:
            preds = preds.reshape(preds.shape[0], -1)
        row = preds[0] if preds.ndim > 1 else preds
    except Exception as exc:
        return None, None, f"Prediction failed: {exc}", None

    idx = int(np.argmax(row))
    conf = float(row[idx])
    if idx >= len(labels):
        return None, None, "Model output does not match configured disease labels. Update class mapping.", None

    gradcam_rel = None
    if user_id is not None:
        try:
            from pathlib import Path

            from app.services.gradcam import save_gradcam_overlay

            rel_parts = abs_path.replace("\\", "/").split("/")
            upload_root = current_app.config["UPLOAD_FOLDER"]
            # abs_path is .../uploads/<uid>/<file>
            stem = Path(abs_path).stem
            user_folder = str(user_id)
            out_abs = os.path.join(upload_root, user_folder, f"gradcam_{stem}.png")
            if save_gradcam_overlay(
                abs_path, model, idx, out_abs, input_scale=input_scale
            ):
                gradcam_rel = f"{user_folder}/gradcam_{stem}.png".replace("\\", "/")
        except Exception:
            gradcam_rel = None

    return labels[idx], conf, None, gradcam_rel


def probe_model_output_size(
    abs_path: str, input_scale: str = "pixel255"
) -> tuple[int | None, str | None]:
    """
    Load model and return softmax size (last dimension of predict output).
    """
    try:
        import numpy as np
        import tensorflow as tf

        model = load_keras_model(abs_path)
        rng = np.random.default_rng(42)
        dummy = rng.random((1, *current_app.config["MODEL_INPUT_SIZE"], 3)).astype(
            np.float32
        )
        if input_scale == "pixel255":
            dummy *= 255.0
        out = model.predict(dummy, verbose=0)
        if isinstance(out, list):
            out = out[-1]
        out = np.asarray(out)
        if out.ndim == 1:
            out = np.expand_dims(out, axis=0)
        if out.ndim > 2:
            out = out.reshape(out.shape[0], -1)
        if out.ndim < 2:
            return None, f"Unexpected model output shape {out.shape}."
        n = int(out.shape[-1])
        if n < 2:
            return None, "Model must have at least 2 output classes."
        if float(out.sum()) <= 0:
            return None, "Model output appears invalid (non-positive sum)."
        return n, None
    except Exception as exc:
        return None, str(exc)


def validate_model_file(abs_path: str, expected_classes: int) -> tuple[bool, str | None]:
    """Check file loads and output width matches expected_classes."""
    n, err = probe_model_output_size(abs_path)
    if err:
        return False, err
    if n != expected_classes:
        return (
            False,
            f"Model output size {n} does not match {expected_classes} disease classes.",
        )
    return True, None
