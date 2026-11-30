import re
import sqlite3
import unicodedata
from contextlib import closing
from pathlib import Path
from dataclasses import replace
from tempfile import TemporaryDirectory

from .catalogs import CATALOGS, DEMO_PLACES, PUBLIC_PLACES
from .config import Settings
from .pilot_data import seed_pilot
from .security import hash_password
from .repositories.conexion import Conexion, bloquear_escritura, conectar_sql, insertar_id
from .repositories.sqlserver import abrir_base, crear_tablas, copiar_sqlite

SCHEMA = Path(__file__).with_name("schema.sql")
MOBILITY_SCHEMA = Path(__file__).with_name("mobility_schema.sql")


def fold(value: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", value.casefold()) if not unicodedata.combining(c))


def connect(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path, check_same_thread=False, timeout=8)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.create_function("fold", 1, fold, deterministic=True)
    return connection


def seed_catalogs(db: Conexion) -> None:
    for table, options in CATALOGS.items():
        existentes = {fila["id"] for fila in db.execute(f"SELECT id FROM {table}")}
        nuevos = [(clave, nombre) for clave, nombre in options.items() if clave not in existentes]
        db.executemany(f"INSERT INTO {table}(id, name) VALUES (?, ?)", nuevos)


def seed_places(db: Conexion) -> None:
    for *values, facilities in DEMO_PLACES:
        columnas = ("name", "category_id", "district_id", "address", "description", "lat", "lng", "image")
        place_id = insertar_id(db, "places", dict(zip(columnas, values)))
        assign_facilities(db, place_id, facilities)


def assign_facilities(db: Conexion, place_id: int, facilities) -> None:
    db.executemany(
        "INSERT INTO place_facilities(place_id, facility_id) VALUES (?, ?)",
        ((place_id, facility) for facility in facilities),
    )


def seed_public_places(db: Conexion) -> None:
    """Amplía una instalación una sola vez, sin sobrescribir sus fichas existentes."""
    version = "public-places-2026-11"
    if db.execute("SELECT 1 AS existe FROM metadata WHERE [key]=?", (version,)).fetchone():
        return
    existentes = {
        (fold(fila["name"].strip()), fila["district_id"])
        for fila in db.execute("SELECT name, district_id FROM places")
    }
    columnas = ("name", "category_id", "district_id", "address", "description", "lat", "lng", "image")
    for values in PUBLIC_PLACES:
        clave = (fold(values[0]), values[2])
        if clave not in existentes:
            insertar_id(db, "places", dict(zip(columnas, values)) | {"is_demo": False})
            existentes.add(clave)
    db.execute("INSERT INTO metadata ([key], value) VALUES (?, ?)", (version, "applied"))


def import_legacy(db: sqlite3.Connection, source: Path) -> None:
    """Importa la edición Node en una sola transacción y conserva los identificadores."""
    requested_columns = {
        "users": "id, name, email, password_hash, role, created_at",
        "favorites": "user_id, place_id",
        "reviews": "id, user_id, place_id, rating, comment, created_at",
    }
    labels = {table: {name: code for code, name in entries.items()} for table, entries in CATALOGS.items()}
    with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as old:
        old.row_factory = sqlite3.Row
        old.execute("BEGIN")
        for row in old.execute("SELECT * FROM places"):
            verified_at = row["created_at"] if row["verified"] and not row["is_demo"] else None
            db.execute(
                "INSERT INTO places(id, name, category_id, district_id, address, description, lat, lng, image, is_demo, verified_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (row["id"], row["name"], labels["categories"][row["category"]],
                 labels["districts"][row["district"]], row["address"], row["description"], row["lat"], row["lng"],
                 row["image"] or "plaza", row["is_demo"], verified_at),
            )
            assign_facilities(db, row["id"], (name for name in CATALOGS["facilities"] if row[name]))
        for table, columns in requested_columns.items():
            rows = old.execute(f"SELECT {columns} FROM {table}").fetchall()
            marks = ", ".join("?" for _ in columns.split(","))
            db.executemany(f"INSERT INTO {table}({columns}) VALUES ({marks})", rows)
        for row in old.execute("SELECT * FROM reports"):
            db.execute(
                "INSERT INTO reports(id, user_id, place_id, location, type_id, title, description, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (row["id"], row["user_id"], row["place_id"], None if row["place_id"] else "Sin ubicación registrada",
                 labels["report_types"][row["type"]], row["title"], row["description"], row["created_at"]),
            )
            db.execute(
                "INSERT INTO report_events(report_id, status_id, actor_id, changed_at) VALUES (?, ?, ?, ?)",
                (row["id"], labels["report_statuses"][row["status"]], row["user_id"], row["created_at"]),
            )
        for row in old.execute("SELECT * FROM saved_routes"):
            db.execute(
                "INSERT INTO saved_routes(id, user_id, name, origin, destination, mode_id, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (row["id"], row["user_id"], row["name"], row["origin"], row["destination"],
                 row["travel_mode"].lower(), row["created_at"]),
            )


def conectar(settings: Settings) -> Conexion:
    return conectar_sql(settings) if settings.motor == "sqlserver" else connect(settings.database)


def administrador_inicial(db: Conexion, settings: Settings) -> None:
    if settings.admin_email or settings.admin_password:
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", settings.admin_email) or len(settings.admin_password) < 12:
            raise ValueError("Configura ADMIN_EMAIL y ADMIN_PASSWORD (al menos 12 caracteres).")
        if db.execute("SELECT 1 FROM users WHERE email=?", (settings.admin_email,)).fetchone() is None:
            db.execute(
                "INSERT INTO users(name, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
                ("Administrador", settings.admin_email, hash_password(settings.admin_password)),
            )


def initialize(settings: Settings) -> None:
    if settings.motor == "sqlserver":
        with closing(abrir_base(settings)) as db, db:
            bloquear_escritura(db, "inicio-ruta-accesible")
            crear_tablas(db)
            if not db.execute("SELECT 1 AS existe FROM metadata WHERE [key]='initialized'").fetchone():
                if settings.database.is_file():
                    copiar_sqlite(db, settings.database)
                elif settings.legacy_database and settings.legacy_database.is_file():
                    with TemporaryDirectory() as carpeta:
                        copia = Path(carpeta) / "importacion.db"
                        initialize(replace(settings, motor="sqlite", database=copia, admin_email="", admin_password=""))
                        copiar_sqlite(db, copia)
            cargar_datos(db, settings)
        return

    path, legacy = settings.database, settings.legacy_database
    if legacy and path.resolve() == legacy.resolve():
        raise ValueError("La base nueva debe tener un archivo distinto a la base de la versión Node.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as db:
        db.execute("PRAGMA journal_mode = WAL")
        db.executescript(SCHEMA.read_text(encoding="utf-8"))
        db.executescript(MOBILITY_SCHEMA.read_text(encoding="utf-8"))
        with db:
            bloquear_escritura(db, "inicio-ruta-accesible")
            cargar_datos(db, settings)


def cargar_datos(db: Conexion, settings: Settings) -> None:
    seed_catalogs(db)
    if not db.execute("SELECT 1 AS existe FROM metadata WHERE [key]='initialized'").fetchone():
        if settings.motor == "sqlite" and settings.legacy_database and settings.legacy_database.is_file():
            import_legacy(db, settings.legacy_database)
            fuente = "legacy"
        else:
            seed_places(db)
            fuente = "demo"
        db.execute("INSERT INTO metadata ([key], value) VALUES ('initialized', ?)", (fuente,))
    seed_public_places(db)
    seed_pilot(db)
    administrador_inicial(db, settings)
