import re
import sqlite3
from contextlib import closing
from pathlib import Path

from .catalogs import CATALOGS, DEMO_PLACES
from .config import Settings
from .mssql import Connection, connect
from .pilot_data import seed_pilot
from .security import hash_password

SCHEMA = Path(__file__).with_name("schema.sql")
MOBILITY_SCHEMA = Path(__file__).with_name("mobility_schema.sql")

LOCK = """
DECLARE @result INT;
EXEC @result = sp_getapplock @Resource = N'ruta_accesible_init', @LockMode = N'Exclusive',
                             @LockOwner = N'Transaction', @LockTimeout = 30000;
IF @result < 0 THROW 51000, N'No se pudo obtener el bloqueo de inicialización.', 1;
"""


def run_script(db: Connection, path: Path) -> None:
    """Ejecuta un archivo .sql de T-SQL separado en bloques por líneas GO."""
    for block in re.split(r"^\s*GO\s*$", path.read_text(encoding="utf-8"), flags=re.MULTILINE | re.IGNORECASE):
        if block.strip():
            db.execute(block)


def seed_catalogs(db: Connection) -> None:
    for table, options in CATALOGS.items():
        for code, name in options.items():
            db.execute(
                f"IF NOT EXISTS (SELECT 1 FROM {table} WHERE id=?) INSERT INTO {table}(id, name) VALUES (?, ?)",
                (code, code, name),
            )


def seed_places(db: Connection) -> None:
    for *values, facilities in DEMO_PLACES:
        place_id = db.execute(
            "INSERT INTO places(name, category_id, district_id, address, description, lat, lng, image) "
            "OUTPUT INSERTED.id VALUES (?, ?, ?, ?, ?, ?, ?, ?)", values
        ).fetchone()[0]
        assign_facilities(db, place_id, facilities)


def assign_facilities(db: Connection, place_id: int, facilities) -> None:
    db.executemany(
        "INSERT INTO place_facilities(place_id, facility_id) VALUES (?, ?)",
        [(place_id, facility) for facility in facilities],
    )


def insert_with_ids(db: Connection, table: str, columns: list[str], rows) -> None:
    """Inserta conservando los identificadores de la base anterior (columnas IDENTITY)."""
    marks = ", ".join("?" for _ in columns)
    db.execute(f"SET IDENTITY_INSERT {table} ON")
    db.executemany(f"INSERT INTO {table}({', '.join(columns)}) VALUES ({marks})", rows)
    db.execute(f"SET IDENTITY_INSERT {table} OFF")


def import_legacy(db: Connection, source: Path) -> None:
    """Importa la edición Node (SQLite) a SQL Server en una sola transacción y conserva los identificadores."""
    labels = {table: {name: code for code, name in entries.items()} for table, entries in CATALOGS.items()}
    with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as old:
        old.row_factory = sqlite3.Row
        old.execute("BEGIN")
        places, place_facilities = [], []
        for row in old.execute("SELECT * FROM places"):
            verified_at = row["created_at"] if row["verified"] and not row["is_demo"] else None
            places.append((
                row["id"], row["name"], labels["categories"][row["category"]], labels["districts"][row["district"]],
                row["address"], row["description"], row["lat"], row["lng"], row["image"] or "plaza",
                bool(row["is_demo"]), verified_at,
            ))
            place_facilities += [(row["id"], name) for name in CATALOGS["facilities"] if row[name]]
        insert_with_ids(db, "places", ["id", "name", "category_id", "district_id", "address", "description",
                                       "lat", "lng", "image", "is_demo", "verified_at"], places)
        db.executemany("INSERT INTO place_facilities(place_id, facility_id) VALUES (?, ?)", place_facilities)

        users = [tuple(r) for r in old.execute("SELECT id, name, email, password_hash, role, created_at FROM users")]
        insert_with_ids(db, "users", ["id", "name", "email", "password_hash", "role", "created_at"], users)
        db.executemany("INSERT INTO favorites(user_id, place_id) VALUES (?, ?)",
                       [tuple(r) for r in old.execute("SELECT user_id, place_id FROM favorites")])
        reviews = [tuple(r) for r in old.execute(
            "SELECT id, user_id, place_id, rating, comment, created_at FROM reviews")]
        insert_with_ids(db, "reviews", ["id", "user_id", "place_id", "rating", "comment", "created_at"], reviews)

        reports, events = [], []
        for row in old.execute("SELECT * FROM reports"):
            reports.append((
                row["id"], row["user_id"], row["place_id"], None if row["place_id"] else "Sin ubicación registrada",
                labels["report_types"][row["type"]], row["title"], row["description"], row["created_at"],
            ))
            events.append((row["id"], labels["report_statuses"][row["status"]], row["user_id"], row["created_at"]))
        insert_with_ids(db, "reports", ["id", "user_id", "place_id", "location", "type_id", "title",
                                        "description", "created_at"], reports)
        db.executemany("INSERT INTO report_events(report_id, status_id, actor_id, changed_at) VALUES (?, ?, ?, ?)", events)

        routes = [
            (row["id"], row["user_id"], row["name"], row["origin"], row["destination"],
             row["travel_mode"].lower(), row["created_at"])
            for row in old.execute("SELECT * FROM saved_routes")
        ]
        insert_with_ids(db, "saved_routes", ["id", "user_id", "name", "origin", "destination", "mode_id",
                                             "created_at"], routes)


def initialize(settings: Settings) -> None:
    legacy = settings.legacy_database
    with closing(connect(settings.db_connection)) as db:
        with db:
            db.execute(LOCK)
            run_script(db, SCHEMA)
            run_script(db, MOBILITY_SCHEMA)
            seed_catalogs(db)
            if db.execute("SELECT 1 FROM metadata WHERE [key]='initialized'").fetchone() is None:
                if legacy and legacy.is_file():
                    import_legacy(db, legacy)
                    source = "legacy"
                else:
                    seed_places(db)
                    source = "demo"
                db.execute("INSERT INTO metadata([key], [value]) VALUES ('initialized', ?)", (source,))
            seed_pilot(db)
            if settings.admin_email or settings.admin_password:
                if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", settings.admin_email) or len(settings.admin_password) < 12:
                    raise ValueError("Configura ADMIN_EMAIL y ADMIN_PASSWORD (al menos 12 caracteres).")
                if db.execute("SELECT 1 FROM users WHERE email=?", (settings.admin_email,)).fetchone() is None:
                    db.execute(
                        "INSERT INTO users(name, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
                        ("Administrador", settings.admin_email, hash_password(settings.admin_password)),
                    )


def reset(settings: Settings) -> None:
    """Borra todas las tablas de la aplicación. Solo para pruebas automáticas."""
    with closing(connect(settings.db_connection)) as db:
        with db:
            db.execute("""
                DECLARE @sql NVARCHAR(MAX) = N'';
                SELECT @sql += N'ALTER TABLE ' + QUOTENAME(SCHEMA_NAME(schema_id)) + N'.' + QUOTENAME(OBJECT_NAME(parent_object_id))
                             + N' DROP CONSTRAINT ' + QUOTENAME(name) + N';' FROM sys.foreign_keys;
                SELECT @sql += N'DROP TABLE ' + QUOTENAME(SCHEMA_NAME(schema_id)) + N'.' + QUOTENAME(name) + N';'
                FROM sys.tables;
                EXEC sp_executesql @sql;
            """)
