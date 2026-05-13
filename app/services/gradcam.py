"""Optional Grad-CAM overlay (requires opencv-python-headless)."""

from __future__ import annotations

import os

import numpy as np
import tensorflow as tf


def save_gradcam_overlay(
    image_abs_path: str,
    model: tf.keras.Model,
    class_index: int,
    output_abs_path: str,
    input_scale: str = "pixel255",
) -> bool:
    """
    Build Grad-CAM heatmap overlay and write to output_abs_path (BGR PNG).
    input_scale: 'unit' if model expects values in [0,1]; else 'pixel255'.
    """
    try:
        import cv2
    except ImportError:
        return False

    from tensorflow.keras.preprocessing import image as keras_image

    img = keras_image.load_img(image_abs_path, target_size=(224, 224))
    img_array = keras_image.img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0).astype("float32")
    if input_scale == "unit":
        img_array = img_array / 255.0

    last_conv = None
    for layer in reversed(model.layers):
        if isinstance(layer, tf.keras.layers.Conv2D):
            last_conv = layer
            break
    if last_conv is None:
        return False

    grad_model = tf.keras.models.Model(
        inputs=model.input, outputs=[last_conv.output, model.output]
    )

    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(img_array)
        if isinstance(predictions, (list, tuple)):
            predictions = predictions[-1]
        predictions = tf.convert_to_tensor(predictions)
        while len(predictions.shape) > 2:
            predictions = tf.squeeze(predictions, axis=1)
        loss = predictions[0, class_index]

    grads = tape.gradient(loss, conv_outputs)
    if grads is None:
        return False

    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    conv_outputs = conv_outputs[0]
    heatmap = tf.reduce_sum(conv_outputs * pooled_grads, axis=-1)
    heatmap = tf.maximum(heatmap, 0)
    heatmap = heatmap / (tf.reduce_max(heatmap) + 1e-8)
    heatmap = heatmap.numpy()
    heatmap = cv2.resize(heatmap, (224, 224))
    heatmap = np.uint8(255 * heatmap)
    heatmap = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)

    original = cv2.imread(image_abs_path)
    if original is None:
        return False
    original = cv2.resize(original, (224, 224))
    superimposed = cv2.addWeighted(original, 0.6, heatmap, 0.4, 0)

    os.makedirs(os.path.dirname(output_abs_path) or ".", exist_ok=True)
    cv2.imwrite(output_abs_path, superimposed)
    return os.path.isfile(output_abs_path)
