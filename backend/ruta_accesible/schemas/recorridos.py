from typing import Literal
from pydantic import model_validator
from .directorio import Address, Input, Title


class DatosRecorrido(Input):
    name: Title
    origin: Address
    destination: Address
    mode_id: Literal["walking", "driving", "bicycling", "transit"]

    @model_validator(mode="after")
    def puntos_distintos(self):
        if self.origin.casefold() == self.destination.casefold():
            raise ValueError("El origen y el destino deben ser diferentes.")
        return self


class Recorrido(DatosRecorrido):
    id: int
    created_at: str
