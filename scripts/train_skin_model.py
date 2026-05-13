"""
Train a skin-disease classifier on the Kaggle dataset layout (one subfolder per class).

Dataset: https://www.kaggle.com/datasets/ismailpromus/skin-diseases-image-dataset
Unzip so you have a directory whose *immediate* children are the 10 class folders
(e.g. .../IMG_CLASSES/Eczema, .../IMG_CLASSES/Melanoma, ...).

TensorFlow assigns class indices in **sorted alphabetical order** of folder names.
This script saves the same order to class_labels.json — use it in Admin → Class order
or when uploading the model (labels are embedded on upload).

Usage (from project root):
  pip install -r requirements.txt
  python scripts/train_skin_model.py --data_dir "D:\\data\\skin\\IMG_CLASSES" --epochs 15

  # HDF5 only (for Admin upload as .h5):
  python scripts/train_skin_model.py --data_dir "D:\\data\\skin\\IMG_CLASSES" --export h5

  # Keras v3 bundle only:
  python scripts/train_skin_model.py --data_dir "D:\\data\\skin\\IMG_CLASSES" --export keras

Outputs (default instance/models/, --export both by default):
  skin_trained.keras  — native Keras 3 format
  skin_trained.h5     — HDF5; same weights/architecture, upload via Admin → Model
  class_labels.json   — class index order for Admin → Class order / diseases

Admin: either upload the .h5 or .keras file; both are validated before activation.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers


def discover_classes(data_dir: Path) -> list[str]:
    subs = sorted(
        [
            p.name
            for p in data_dir.iterdir()
            if p.is_dir() and not p.name.startswith(".")
        ]
    )
    if len(subs) < 2:
        raise SystemExit(
            f"Expected class subfolders under {data_dir}, found: {subs or 'none'}"
        )
    return subs


def count_per_class(data_dir: Path, class_names: list[str]) -> list[int]:
    counts = []
    exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    for name in class_names:
        d = data_dir / name
        n = sum(1 for f in d.rglob("*") if f.suffix.lower() in exts)
        counts.append(max(n, 1))
    return counts


def make_class_weights(counts: list[int]) -> dict[int, float]:
    """Inverse-frequency style weights to soften imbalance."""
    total = sum(counts)
    n = len(counts)
    return {i: total / (n * counts[i]) for i in range(n)}


def augment_image(image, label):
    """Dataset-only augmentation so the saved model matches Flask inference."""
    image = tf.image.random_flip_left_right(image)
    image = tf.image.random_brightness(image, 0.08)
    return image, label


def build_model(
    num_classes: int, img_size: int
) -> tuple[keras.Model, keras.Model]:
    base = keras.applications.MobileNetV2(
        input_shape=(img_size, img_size, 3),
        include_top=False,
        weights="imagenet",
    )
    base.trainable = False

    inputs = keras.Input(shape=(img_size, img_size, 3))
    x = layers.Rescaling(1.0 / 127.5, offset=-1)(inputs)
    x = base(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.25)(x)
    outputs = layers.Dense(num_classes, activation="softmax", dtype="float32")(x)
    return keras.Model(inputs, outputs), base


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    default_out = root / "instance" / "models"

    ap = argparse.ArgumentParser(description="Train skin disease CNN (Kaggle folder layout)")
    ap.add_argument(
        "--data_dir",
        type=Path,
        required=True,
        help="Path to folder containing class subfolders (e.g. IMG_CLASSES)",
    )
    ap.add_argument("--epochs", type=int, default=12)
    ap.add_argument("--batch_size", type=int, default=32)
    ap.add_argument("--img_size", type=int, default=224)
    ap.add_argument("--learning_rate", type=float, default=1e-3)
    ap.add_argument("--validation_split", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--output_dir", type=Path, default=default_out)
    ap.add_argument(
        "--export",
        choices=("both", "keras", "h5"),
        default="both",
        help="File format(s) to write after training (default: both .keras and .h5)",
    )
    ap.add_argument(
        "--fine_tune_epochs",
        type=int,
        default=0,
        help="If >0, unfreeze base and train this many extra epochs (smaller LR)",
    )
    args = ap.parse_args()

    data_dir = args.data_dir.expanduser().resolve()
    if not data_dir.is_dir():
        print("data_dir is not a directory:", data_dir, file=sys.stderr)
        return 1

    class_names = discover_classes(data_dir)
    num_classes = len(class_names)
    print(f"Found {num_classes} classes (alphabetical index = model output index):")
    for i, name in enumerate(class_names):
        print(f"  {i}: {name}")

    counts = count_per_class(data_dir, class_names)
    class_weight = make_class_weights(counts)
    print("Class weights (inverse freq.):", {class_names[k]: round(v, 3) for k, v in class_weight.items()})

    train_ds = keras.utils.image_dataset_from_directory(
        data_dir,
        validation_split=args.validation_split,
        subset="training",
        seed=args.seed,
        image_size=(args.img_size, args.img_size),
        batch_size=args.batch_size,
        label_mode="categorical",
    )
    val_ds = keras.utils.image_dataset_from_directory(
        data_dir,
        validation_split=args.validation_split,
        subset="validation",
        seed=args.seed,
        image_size=(args.img_size, args.img_size),
        batch_size=args.batch_size,
        label_mode="categorical",
    )

    # Match folder order to dataset class names (sorted)
    ds_names = train_ds.class_names
    if ds_names != class_names:
        print("Warning: class name order from generator:", ds_names, file=sys.stderr)
        class_names = list(ds_names)
        num_classes = len(class_names)

    train_ds = (
        train_ds.map(augment_image, num_parallel_calls=tf.data.AUTOTUNE)
        .cache()
        .shuffle(2048)
        .prefetch(tf.data.AUTOTUNE)
    )
    val_ds = val_ds.cache().prefetch(tf.data.AUTOTUNE)

    model, mobilenet_base = build_model(num_classes, args.img_size)
    model.compile(
        optimizer=keras.optimizers.Adam(args.learning_rate),
        loss=keras.losses.CategoricalCrossentropy(),
        metrics=["accuracy"],
    )

    callbacks = [
        keras.callbacks.EarlyStopping(
            monitor="val_accuracy", patience=4, restore_best_weights=True
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=2, min_lr=1e-6
        ),
    ]

    model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=args.epochs,
        class_weight=class_weight,
        callbacks=callbacks,
        verbose=1,
    )

    if args.fine_tune_epochs > 0:
        mobilenet_base.trainable = True
        for layer in mobilenet_base.layers[:-30]:
            layer.trainable = False
        model.compile(
            optimizer=keras.optimizers.Adam(1e-5),
            loss=keras.losses.CategoricalCrossentropy(),
            metrics=["accuracy"],
        )
        model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=args.fine_tune_epochs,
            class_weight=class_weight,
            verbose=1,
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    stem = args.output_dir / "skin_trained"
    keras_path = stem.with_suffix(".keras")
    h5_path = stem.with_suffix(".h5")
    labels_path = args.output_dir / "class_labels.json"

    if args.export in ("both", "keras"):
        model.save(keras_path)
        print("\nSaved (Keras):", keras_path)

    if args.export in ("both", "h5"):
        try:
            # Keras 3 infers HDF5 from the .h5 suffix
            model.save(str(h5_path))
            print("Saved (HDF5): ", h5_path)
        except Exception as exc:
            print(
                "Could not write .h5 (install: pip install h5py):",
                exc,
                file=sys.stderr,
            )
            if args.export == "h5":
                return 1

    with open(labels_path, "w", encoding="utf-8") as f:
        json.dump(class_names, f, indent=2)
    print("Labels:       ", labels_path)

    print("\nNext steps:")
    print("  1) Admin → Diseases: names + sort_order must match class_labels.json.")
    print("  2) Admin → Model: upload skin_trained.h5 OR skin_trained.keras.")
    print("  3) Or copy files into instance/models/ and activate from the admin panel.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
