"""Comprueba la conexión real y permite preparar la base sin arrancar Angular."""
import argparse
import json
from contextlib import closing

from backend.ruta_accesible.config import Settings
from backend.ruta_accesible.database import conectar, initialize


def main() -> int:
    parser = argparse.ArgumentParser(description="Comprueba SQL Server y las tablas de Ruta Accesible.")
    parser.add_argument("--preparar", action="store_true", help="Crea el esquema y carga el catálogo si hace falta.")
    args = parser.parse_args()
    settings = Settings.from_env()
    if settings.motor != "sqlserver":
        print("La configuración debe usar DATABASE_ENGINE=sqlserver para esta comprobación.")
        return 1
    try:
        if args.preparar:
            initialize(settings)
        with closing(conectar(settings)) as db:
            version = db.execute("SELECT CAST(SERVERPROPERTY('ProductMajorVersion') AS int) AS version, DB_NAME() AS base").fetchone()
            if version["version"] < 16:
                raise ValueError("Se requiere SQL Server 2022 o posterior.")
            counts = {name: db.execute(f"SELECT COUNT(*) AS cantidad FROM dbo.[{name}]").fetchone()["cantidad"]
                      for name in ("places", "users", "saved_routes", "reports", "map_segments")}
            print(json.dumps({"conexion": "correcta", **version, "registros": counts}, ensure_ascii=False, indent=2))
        return 0
    except Exception:
        print("No se pudo comprobar la base. Verifica que el motor SQL Server 2022 esté instalado y encendido,")
        print("que SQLSERVER_SERVIDOR y SQLSERVER_BASE en .env sean correctos y que tu cuenta tenga acceso.")
        print("SSMS es la herramienta de administración; el motor debe instalarse por separado.")
        print("Si el servidor ya existe, ejecuta este comando con --preparar para crear la base y las tablas.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
