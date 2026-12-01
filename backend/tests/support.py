import os
import re
import unittest

from backend.ruta_accesible.config import Settings
from backend.ruta_accesible.database import reset


def make_settings(**options) -> Settings:
    """Configuración para pruebas con SQL Server.

    Define TEST_SQLSERVER_CONNECTION_STRING con una base exclusiva para pruebas (su nombre debe incluir
    «test» o «prueba»), porque cada prueba borra y vuelve a crear todas las tablas.
    """
    connection = os.environ.get("TEST_SQLSERVER_CONNECTION_STRING", "").strip()
    if not connection:
        raise unittest.SkipTest("Define TEST_SQLSERVER_CONNECTION_STRING para ejecutar las pruebas con SQL Server.")
    name = re.search(r"DATABASE=([^;]+)", connection, re.IGNORECASE)
    if not name or not any(word in name.group(1).lower() for word in ("test", "prueba")):
        raise RuntimeError("Por seguridad, la base de pruebas debe llamarse algo como RutaAccesible_Test.")
    settings = Settings(db_connection=connection, legacy_database=None, **options)
    reset(settings)
    return settings
