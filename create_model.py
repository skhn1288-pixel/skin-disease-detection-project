"""
Generate a demo Keras model matching the number of disease classes in the database.
Run after seeding: python seed.py && python create_model.py
Or run create_model.py with --classes 8 for a fresh file before first seed.
"""
import argparse
import json
import os
import sys

import tensorflow as tf

BASE = os.path.abspath(os.path.dirname(__file__))
INSTANCE = os.path.join(BASE, "instance", "models")
DEFAULT_NAME = "skin_model.keras"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--classes", type=int, default=None)
    args = parser.parse_args()

    os.makedirs(INSTANCE, exist_ok=True)
    num_classes = args.classes

    if num_classes is None:
        db_path = os.path.join(BASE, "instance", "skin_app.db")
        if os.path.isfile(db_path):
            import sqlite3

            con = sqlite3.connect(db_path)
            cur = con.cursor()
            cur.execute("SELECT COUNT(*) FROM diseases")
            num_classes = cur.fetchone()[0] or 8
            con.close()
        else:
            num_classes = 8

    model = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(224, 224, 3)),
            tf.keras.layers.Rescaling(1.0 / 255.0),
            tf.keras.layers.Conv2D(32, 3, activation="relu", padding="same"),
            tf.keras.layers.MaxPooling2D(2),
            tf.keras.layers.Conv2D(64, 3, activation="relu", padding="same"),
            tf.keras.layers.MaxPooling2D(2),
            tf.keras.layers.Flatten(),
            tf.keras.layers.Dense(128, activation="relu"),
            tf.keras.layers.Dense(num_classes, activation="softmax"),
        ]
    )
    model.compile(optimizer="adam", loss="categorical_crossentropy", metrics=["accuracy"])
    out_path = os.path.join(INSTANCE, DEFAULT_NAME)
    model.save(out_path)
    meta = {"num_classes": num_classes, "path": out_path}
    print("Saved demo model:", json.dumps(meta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
