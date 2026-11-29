"""Prepara el esquema T-SQL y copia la edición SQLite dentro de una sola transacción."""
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

from ..config import ROOT, Settings
from .conexion import SQLServer, conectar_sql, conservar_ids

TABLAS = (
    "metadata", "districts", "categories", "facilities", "report_types", "report_statuses", "travel_modes",
    "users", "sessions", "places", "place_facilities", "favorites", "reviews", "reports", "report_events",
    "saved_routes", "map_junctions", "map_segments", "segment_checks", "report_locations",
    "place_access", "route_preferences", "curated_walks",
)
IDENTIDADES = {"users", "places", "reviews", "reports", "report_events", "saved_routes",
               "map_junctions", "map_segments", "segment_checks", "curated_walks"}
ESQUEMA = ROOT / "database" / "sqlserver" / "02_tablas.sql"


def abrir_base(settings: Settings):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", settings.base_sql) or settings.base_sql.lower() in {
        "master", "model", "msdb", "tempdb"
    }:
        raise ValueError("Usa un nombre propio para la base de Ruta Accesible.")
    try:
        return conectar_sql(settings)
    except Exception as error:
        if "4060" not in str(error):
            raise
    # Solo la primera instalación necesita permiso para crear una base en el servidor.
    with closing(conectar_sql(settings, "master", autocommit=True)) as master:
        nombre = settings.base_sql
        if not master.execute("SELECT name FROM sys.databases WHERE name=?", (nombre,)).fetchone():
            try:
                master.execute(f"CREATE DATABASE [{nombre}]")
                master.execute(f"ALTER DATABASE [{nombre}] SET COMPATIBILITY_LEVEL = 160")
            except Exception as error:
                if "1801" not in str(error):
                    raise
    return conectar_sql(settings)


def crear_tablas(db: SQLServer):
    version = db.execute("SELECT CAST(SERVERPROPERTY('ProductMajorVersion') AS int) AS mayor").fetchone()["mayor"]
    if version < 16:
        raise RuntimeError("Esta edición requiere SQL Server 2022 (16.x) o posterior.")
    for lote in re.split(r"(?mi)^\s*GO\s*$", ESQUEMA.read_text(encoding="utf-8")):
        if lote.strip():
            db.execute(lote)


def copiar_sqlite(db: SQLServer, ruta):
    with closing(sqlite3.connect(ruta.resolve().as_uri() + "?mode=ro", uri=True)) as origen:
        origen.execute("BEGIN")
        disponibles = {t[0] for t in origen.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"users", "places", "metadata", "districts"} <= disponibles:
            raise ValueError("La base de origen no tiene el esquema de Ruta Accesible con FastAPI.")
        if origen.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("La base de origen contiene referencias inválidas.")
        for tabla in TABLAS:
            if tabla not in disponibles:
                continue
            if db.execute(f"SELECT TOP (1) 1 AS existe FROM dbo.[{tabla}]").fetchone():
                raise ValueError(f"La tabla {tabla} ya contiene datos. Usa una base de destino nueva para migrar.")
            filas = origen.execute(f"SELECT * FROM [{tabla}]")
            columnas = [c[0] for c in filas.description]
            nombres = ", ".join(f"[{c}]" for c in columnas)
            marcas = ", ".join("?" for _ in columnas)
            sql = f"INSERT INTO dbo.[{tabla}] ({nombres}) VALUES ({marcas})"
            def convertir(fila):
                valores = list(fila)
                for index, campo in enumerate(columnas):
                    if campo.endswith("_at") and campo != "expires_at" and valores[index]:
                        fecha = datetime.fromisoformat(valores[index])
                        if fecha.tzinfo:
                            fecha = fecha.astimezone(timezone.utc).replace(tzinfo=None)
                        valores[index] = fecha
                return valores
            with conservar_ids(db, tabla, tabla in IDENTIDADES):
                db.executemany(sql, (convertir(fila) for fila in filas))
