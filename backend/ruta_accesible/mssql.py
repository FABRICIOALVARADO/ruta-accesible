"""Conexión a SQL Server 2022 con pyodbc.

Ofrece una interfaz parecida a la de sqlite3 (filas accesibles por nombre,
``with db:`` para confirmar o revertir) para que el resto del backend cambie poco.
"""
from __future__ import annotations

from typing import Any, Iterable, Iterator, Sequence

import pyodbc

IntegrityError = pyodbc.IntegrityError
Error = pyodbc.Error

# Marca de tiempo UTC en el mismo formato ISO que usaba SQLite (2026-11-24T21:20:00.123Z).
NOW = "CONVERT(NVARCHAR(30), CAST(SYSUTCDATETIME() AS DATETIME2(3)), 126) + 'Z'"


class DatabaseUnavailable(RuntimeError):
    """No se pudo abrir la conexión; el mensaje explica qué revisar."""


class Row:
    """Fila de resultados: se lee por posición o por nombre y funciona con dict(row)."""

    __slots__ = ("_names", "_index", "_values")

    def __init__(self, names: tuple[str, ...], index: dict[str, int], values: tuple) -> None:
        self._names, self._index, self._values = names, index, values

    def __getitem__(self, key: int | str) -> Any:
        if isinstance(key, str):
            try:
                return self._values[self._index[key.lower()]]
            except KeyError:
                raise IndexError(f"No existe la columna {key!r}.") from None
        return self._values[key]

    def keys(self) -> list[str]:
        return list(self._names)

    def __iter__(self) -> Iterator[Any]:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)

    def __repr__(self) -> str:
        return f"Row({dict(zip(self._names, self._values))})"


class Cursor:
    def __init__(self, raw: pyodbc.Cursor) -> None:
        self._raw = raw
        self._names = tuple(column[0] for column in (raw.description or ()))
        self._index: dict[str, int] = {}
        for position, name in enumerate(self._names):
            self._index.setdefault(name.lower(), position)

    @property
    def rowcount(self) -> int:
        return self._raw.rowcount

    def _wrap(self, values: Any) -> Row | None:
        return None if values is None else Row(self._names, self._index, tuple(values))

    def fetchone(self) -> Row | None:
        return self._wrap(self._raw.fetchone()) if self._names else None

    def fetchall(self) -> list[Row]:
        return [self._wrap(values) for values in self._raw.fetchall()] if self._names else []

    def __iter__(self) -> Iterator[Row]:
        while (row := self.fetchone()) is not None:
            yield row


class Connection:
    """Conexión con transacción implícita: ``with db:`` confirma o revierte al salir."""

    def __init__(self, raw: pyodbc.Connection) -> None:
        self._raw = raw

    def execute(self, sql: str, params: Sequence[Any] = ()) -> Cursor:
        cursor = self._raw.cursor()
        cursor.execute(sql, tuple(params)) if params else cursor.execute(sql)
        return Cursor(cursor)

    def executemany(self, sql: str, rows: Iterable[Sequence[Any]]) -> None:
        data = [tuple(row) for row in rows]
        if data:
            self._raw.cursor().executemany(sql, data)

    def commit(self) -> None:
        self._raw.commit()

    def rollback(self) -> None:
        self._raw.rollback()

    def close(self) -> None:
        self._raw.close()

    def __enter__(self) -> "Connection":
        return self

    def __exit__(self, kind, error, trace) -> None:
        self.rollback() if kind else self.commit()


def explain(error: pyodbc.Error) -> str:
    text = str(error)
    if "Data source name not found" in text or "Can't open lib" in text:
        return "No se encontró el controlador ODBC. Instala «ODBC Driver 18 for SQL Server» o ajusta DB_DRIVER en .env."
    if "Login failed" in text:
        return "SQL Server rechazó el usuario o la contraseña. Revisa DB_USER y DB_PASSWORD (o usa DB_TRUSTED=1)."
    if "Cannot open database" in text:
        return "La base de datos no existe. Créala primero con database/crear_base.sql."
    if "certificate" in text.lower():
        return "Falló el certificado TLS. Para desarrollo local usa DB_TRUST_CERT=yes."
    return "No se pudo conectar. Revisa que SQL Server esté encendido, que TCP/IP esté habilitado y DB_SERVER/DB_PORT."


def connect(connection_string: str) -> Connection:
    try:
        return Connection(pyodbc.connect(connection_string, autocommit=False, timeout=15))
    except pyodbc.Error as error:
        raise DatabaseUnavailable(f"{explain(error)}\nDetalle: {error}") from error
