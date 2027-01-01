from typing import Literal

from pydantic import Field

from app.schemas.base import APIModel


class PastaBaseItemCreate(APIModel):
    producto: Literal["tomate", "cebolla", "ajo", "sal", "azucar", "oregano"]
    cantidad: int = Field(ge=5, le=1000, examples=[5, 100, 1000])


class PastaBaseItemRead(PastaBaseItemCreate):
    idPrecio: int
    total: float = Field(ge=0)

    cantidad: int = Field(ge=0)


class PastaBaseCreate(APIModel):
    estado: bool = True
    list_items: list[PastaBaseItemCreate] = Field(min_length=1)


class PastaBaseRead(APIModel):
    idPastaBase: int
    estado: bool
    list_items: list[PastaBaseItemRead]


class PastaBaseUpdate(APIModel):
    estado: bool = True
    list_items: list[PastaBaseItemCreate] = Field(
        default_factory=list, min_length=1
    )


class PastaBaseCreated(PastaBaseRead):
    cantidad_total: int = Field(ge=0)
    total: float = Field(ge=0)
