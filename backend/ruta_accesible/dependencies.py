import time
from contextlib import closing
from .repositories.conexion import Conexion
from typing import Annotated, Iterator

from fastapi import Depends, HTTPException, Request

from .database import conectar
from .security import COOKIE_NAME, token_hash


def get_db(request: Request) -> Iterator[Conexion]:
    with closing(conectar(request.app.state.settings)) as db:
        yield db


Database = Annotated[Conexion, Depends(get_db)]


def current_user(request: Request, db: Database) -> dict | None:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    fila = db.execute(
        "SELECT u.* FROM users u JOIN sessions s ON s.user_id=u.id "
        "WHERE s.token_hash=? AND s.expires_at>?",
        (token_hash(token), int(time.time())),
    ).fetchone()
    return dict(fila) if fila else None


def require_user(user: Annotated[dict | None, Depends(current_user)]) -> dict:
    if user is None:
        raise HTTPException(401, "Inicia sesión para continuar.")
    return user


def require_admin(user: Annotated[dict, Depends(require_user)]) -> dict:
    if user["role"] != "admin":
        raise HTTPException(403, "Esta acción requiere un administrador.")
    return user


OptionalUser = Annotated[dict | None, Depends(current_user)]
Member = Annotated[dict, Depends(require_user)]
Admin = Annotated[dict, Depends(require_admin)]
