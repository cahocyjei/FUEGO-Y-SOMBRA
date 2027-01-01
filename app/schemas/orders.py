from typing import Literal

from pydantic import Field

from app.schemas.base import APIModel


class PedidoItem(APIModel):
    idPizza: int = Field(gt=0)
    cantidad: int = Field(gt=0)


class PedidoCreate(APIModel):
    items: list[PedidoItem] = Field(min_length=1)


class PedidoEstadoUpdate(APIModel):
    estado: Literal["pendiente", "preparando", "listo", "en_camino", "entregado", "cancelado"]
