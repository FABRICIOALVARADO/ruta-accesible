from ..schemas.recorridos import DatosRecorrido
from ..models.recorridos import Recorrido
from .conexion import Conexion, insertar_id

CONSULTA = "SELECT id, name, origin, destination, mode_id, created_at FROM saved_routes WHERE user_id=?"


class RecorridosSQL:
    def __init__(self, db: Conexion):
        self.db = db

    def listar(self, usuario: int) -> list[Recorrido]:
        filas = self.db.execute(CONSULTA + " ORDER BY id DESC", (usuario,))
        return [Recorrido.model_validate(dict(fila)) for fila in filas]

    def _obtener(self, usuario: int, identificador: int) -> Recorrido:
        fila = self.db.execute(CONSULTA + " AND id=?", (usuario, identificador)).fetchone()
        return Recorrido.model_validate(dict(fila))

    def crear(self, usuario: int, datos: DatosRecorrido) -> Recorrido:
        with self.db:
            identificador = insertar_id(self.db, "saved_routes", datos.model_dump() | {"user_id": usuario})
            return self._obtener(usuario, identificador)

    def editar(self, usuario: int, identificador: int, datos: DatosRecorrido) -> Recorrido | None:
        with self.db:
            cambio = self.db.execute(
                "UPDATE saved_routes SET name=?, origin=?, destination=?, mode_id=? WHERE user_id=? AND id=?",
                (datos.name, datos.origin, datos.destination, datos.mode_id, usuario, identificador),
            )
            if cambio.rowcount == 0:
                return None
            return self._obtener(usuario, identificador)

    def eliminar(self, usuario: int, identificador: int) -> bool:
        with self.db:
            cambio = self.db.execute("DELETE FROM saved_routes WHERE user_id=? AND id=?", (usuario, identificador))
            return cambio.rowcount == 1
