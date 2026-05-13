"""
Import / update 24 DermNet classes: sort_order, penyebab, pengobatan (Indonesian).

Run from project root after app can connect to DB:
  python scripts/import_dermnet_catalog.py

Uses app/data/dermnet_info.py and dermnet_class_labels.json (same folder as project root).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app
from app.data.dermnet_info import DISEASE_INFO
from app.extensions import db
from app.models import Disease


def main() -> int:
    labels_path = ROOT / "dermnet_class_labels.json"
    if not labels_path.is_file():
        print("Missing dermnet_class_labels.json in project root.", file=sys.stderr)
        return 1

    class_names = json.loads(labels_path.read_text(encoding="utf-8"))
    if not isinstance(class_names, list) or len(class_names) != 24:
        print("Expected 24 class names in dermnet_class_labels.json", file=sys.stderr)
        return 1

    app = create_app()
    with app.app_context():
        for i, name in enumerate(class_names):
            info = DISEASE_INFO.get(name, {})
            penyebab = info.get("penyebab")
            pengobatan = info.get("pengobatan")
            d = Disease.query.filter_by(name=name).first()
            if d:
                d.sort_order = i
                d.penyebab = penyebab
                d.pengobatan = pengobatan
            else:
                db.session.add(
                    Disease(
                        name=name,
                        sort_order=i,
                        penyebab=penyebab,
                        pengobatan=pengobatan,
                    )
                )
        db.session.commit()
        print(f"Upserted {len(class_names)} DermNet disease rows (sort_order 0..23).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
