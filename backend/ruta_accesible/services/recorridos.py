from ..interfaces.recorridos import RepositorioRecorridos
from ..schemas.recorridos import DatosRecorrido
from ..models.recorridos import Recorrido


class RecorridoNoDisponible(Exception):
    """La cuenta no tiene un recorrido con este identificador."""


class ServicioRecorridos:
    def __init__(self, repositorio: RepositorioRecorridos):
        self.repositorio = repositorio

    def listar(self, usuario: int) -> list[Recorrido]:
        return self.repositorio.listar(usuario)

    def crear(self, usuario: int, datos: DatosRecorrido) -> Recorrido:
        return self.repositorio.crear(usuario, datos)

    def editar(self, usuario: int, identificador: int, datos: DatosRecorrido) -> Recorrido:
        recorrido = self.repositorio.editar(usuario, identificador, datos)
        if recorrido is None:
            raise RecorridoNoDisponible()
        return recorrido

    def eliminar(self, usuario: int, identificador: int) -> None:
        if not self.repositorio.eliminar(usuario, identificador):
            raise RecorridoNoDisponible()
