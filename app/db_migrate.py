"""Lightweight SQLite column adds for existing databases (no Alembic)."""

from sqlalchemy import inspect, text

from app.extensions import db


def apply_sqlite_migrations():
    if db.engine.dialect.name != "sqlite":
        return
    insp = inspect(db.engine)
    tables = insp.get_table_names()

    def cols(table: str) -> set[str]:
        if table not in tables:
            return set()
        return {c["name"] for c in insp.get_columns(table)}

    statements: list[tuple[str, str]] = []

    u = cols("users")
    if "phone" not in u:
        statements.append(("users", "phone VARCHAR(32)"))
    if "organization" not in u:
        statements.append(("users", "organization VARCHAR(120)"))
    if "country" not in u:
        statements.append(("users", "country VARCHAR(80)"))

    p = cols("predictions")
    if "title" not in p:
        statements.append(("predictions", "title VARCHAR(200)"))
    if "user_notes" not in p:
        statements.append(("predictions", "user_notes TEXT"))
    if "updated_at" not in p:
        statements.append(("predictions", "updated_at DATETIME"))
    if "gradcam_path" not in p:
        statements.append(("predictions", "gradcam_path VARCHAR(500)"))

    d = cols("diseases")
    if "penyebab" not in d:
        statements.append(("diseases", "penyebab TEXT"))
    if "pengobatan" not in d:
        statements.append(("diseases", "pengobatan TEXT"))

    m = cols("model_artifacts")
    if "input_scale" not in m:
        statements.append(("model_artifacts", "input_scale VARCHAR(20) DEFAULT 'pixel255'"))

    if not statements:
        return

    with db.engine.begin() as conn:
        for table, coldef in statements:
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {coldef}"))
        try:
            conn.execute(
                text(
                    "UPDATE model_artifacts SET input_scale = 'pixel255' "
                    "WHERE input_scale IS NULL OR input_scale = ''"
                )
            )
        except Exception:
            pass
