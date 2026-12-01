"""Acceso a SQL Server por ODBC y operaciones que cambian entre los dos motores."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any

from ..config import Settings, parse_odbc


def ahora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _dato(valor):
    if isinstance(valor, datetime):
        return valor.isoformat(timespec="milliseconds") + "Z"
    return valor


class Resultado:
    def __init__(self, cursor):
        self.rowcount = cursor.rowcount
        self.filas = []
        if cursor.description:
            nombres = [item[0] for item in cursor.description]
            self.filas = [dict(zip(nombres, map(_dato, fila))) for fila in cursor.fetchall()]

    def fetchone(self):
        return self.filas[0] if self.filas else None

    def fetchall(self):
        return self.filas

    def __iter__(self):
        return iter(self.filas)


class SQLServer:
    def __init__(self, conexion, driver):
        self.conexion = conexion
        self.driver = driver

    def execute(self, consulta, valores=()):
        cursor = self.conexion.cursor()
        try:
            cursor.execute(consulta, tuple(valores))
            return Resultado(cursor)
        except self.driver.IntegrityError as error:
            raise ConflictoIntegridad("Los datos incumplen una restricción.") from error
        finally:
            cursor.close()

    def executemany(self, consulta, filas):
        cursor = self.conexion.cursor()
        try:
            for fila in filas:
                cursor.execute(consulta, tuple(fila))
        finally:
            cursor.close()

    def close(self):
        self.conexion.close()

    def __enter__(self):
        return self

    def __exit__(self, tipo, error, traza):
        if tipo is None:
            self.conexion.commit()
        else:
            self.conexion.rollback()


class ConflictoIntegridad(Exception):
    pass


ErroresIntegridad = (ConflictoIntegridad, sqlite3.IntegrityError)
Conexion = sqlite3.Connection | SQLServer


def cadena_sql(settings: Settings, base: str | None = None) -> str:
    def valor(cadena: str) -> str:
        return "{" + cadena.replace("}", "}}") + "}"
    if settings.conexion_sql:
        datos = parse_odbc(settings.conexion_sql)
        # Sustituye el atributo completo: nunca añade otro DATABASE ambiguo.
        datos["DATABASE"] = base or settings.base_sql
        return ";".join(key + "=" + valor(value) for key, value in datos.items())
    datos = [
        "DRIVER=" + valor(settings.controlador_sql), "SERVER=" + valor(settings.servidor),
        "DATABASE=" + valor(base or settings.base_sql), "Encrypt=" + ("yes" if settings.cifrar_sql else "no"),
        "TrustServerCertificate=" + ("yes" if settings.confiar_certificado else "no"),
    ]
    trusted = settings.autenticacion_windows
    if trusted is True or (trusted is None and not settings.usuario_sql):
        datos.append("Trusted_Connection=yes")
    else:
        datos.extend(["UID=" + valor(settings.usuario_sql), "PWD=" + valor(settings.clave_sql)])
    return ";".join(datos)


def conectar_sql(settings: Settings, base: str | None = None, *, autocommit=False) -> SQLServer:
    try:
        import pyodbc
    except ImportError as error:
        raise RuntimeError("Instala las dependencias de backend/requirements.txt para conectar SQL Server.") from error
    return SQLServer(pyodbc.connect(cadena_sql(settings, base), timeout=6, autocommit=autocommit), pyodbc)


def insertar_id(db: Conexion, tabla: str, campos: dict[str, Any]) -> int:
    """Los identificadores de tabla y columna provienen solo del repositorio."""
    columnas = ", ".join(f"[{c}]" for c in campos)
    marcas = ", ".join("?" for _ in campos)
    salida = " OUTPUT INSERTED.id" if isinstance(db, SQLServer) else ""
    resultado = db.execute(f"INSERT INTO {tabla} ({columnas}){salida} VALUES ({marcas})", tuple(campos.values()))
    return resultado.fetchone()["id"] if salida else resultado.lastrowid


def bloquear_escritura(db: Conexion, recurso: str) -> None:
    """Serializa las decisiones que dependen del estado leído dentro de la transacción."""
    if isinstance(db, SQLServer):
        db.execute("""
            IF @@TRANCOUNT = 0 BEGIN TRANSACTION;
            DECLARE @estado int;
            EXEC @estado = sys.sp_getapplock @Resource=?, @LockMode='Exclusive',
                @LockOwner='Transaction', @LockTimeout=10000;
            IF @estado < 0 THROW 50001, 'No se pudo reservar la operación.', 1;
        """, (recurso,))
    elif not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")


def guardar_unico(db: Conexion, tabla: str, clave: dict, datos: dict) -> None:
    """Inserta o actualiza una clave dentro de la transacción del llamador."""
    bloquear_escritura(db, f"{tabla}:" + ":".join(str(v) for v in clave.values()))
    condicion = " AND ".join(f"[{c}]=?" for c in clave)
    if db.execute(f"SELECT 1 AS existe FROM {tabla} WHERE {condicion}", tuple(clave.values())).fetchone():
        if datos:
            asignaciones = ", ".join(f"[{c}]=?" for c in datos)
            db.execute(f"UPDATE {tabla} SET {asignaciones} WHERE {condicion}", (*datos.values(), *clave.values()))
        return
    campos = clave | datos
    columnas = ", ".join(f"[{c}]" for c in campos)
    marcas = ", ".join("?" for _ in campos)
    db.execute(f"INSERT INTO {tabla} ({columnas}) VALUES ({marcas})", tuple(campos.values()))


@contextmanager
def conservar_ids(db: SQLServer, tabla: str, identidad: bool):
    if identidad:
        db.execute(f"SET IDENTITY_INSERT dbo.[{tabla}] ON")
    try:
        yield
    finally:
        if identidad:
            db.execute(f"SET IDENTITY_INSERT dbo.[{tabla}] OFF")
