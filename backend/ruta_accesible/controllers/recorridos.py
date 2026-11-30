from typing import Annotated
from fastapi import APIRouter, Depends

from ..dependencies import Database, Member
from ..repositories.recorridos import RecorridosSQL
from ..schemas.recorridos import DatosRecorrido
from ..models.recorridos import Recorrido
from ..services.recorridos import ServicioRecorridos

router = APIRouter(prefix="/me/routes", tags=["Mis recorridos"])


def servicio(db: Database) -> ServicioRecorridos:
    return ServicioRecorridos(RecorridosSQL(db))


Servicio = Annotated[ServicioRecorridos, Depends(servicio)]


@router.get("", response_model=list[Recorrido])
def listar(user: Member, recorridos: Servicio):
    return recorridos.listar(user["id"])


@router.post("", status_code=201, response_model=Recorrido)
def crear(datos: DatosRecorrido, user: Member, recorridos: Servicio):
    return recorridos.crear(user["id"], datos)


@router.put("/{route_id}", response_model=Recorrido)
def editar(route_id: int, datos: DatosRecorrido, user: Member, recorridos: Servicio):
    return recorridos.editar(user["id"], route_id, datos)


@router.delete("/{route_id}", status_code=204)
def eliminar(route_id: int, user: Member, recorridos: Servicio):
    recorridos.eliminar(user["id"], route_id)
