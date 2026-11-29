import os
from dataclasses import replace
from uuid import uuid4

from backend.ruta_accesible.config import Settings


def ajustes_prueba(**opciones) -> Settings:
    # Cada prueba de integración recibe una base independiente en el servidor de pruebas.
    if os.environ.get("RUTA_PRUEBAS_SQLSERVER") == "1":
        return replace(Settings.from_env(), motor="sqlserver", base_sql="RutaPrueba_" + uuid4().hex, **opciones)
    return Settings(motor="sqlite", **opciones)
