from typing import Literal

from pydantic import Field, field_validator

from app.schemas.base import APIModel


class MasaBaseItemCreate(APIModel):
    producto: Literal[
        "harina",
        "levadura",
        "aceite",
        "agua",
        "azucar",
        "azúcar",
        "sal",
    ]
    cantidad: int = Field(ge=5, le=1000, examples=[5, 100, 1000])

    @field_validator("producto", mode="before")
    @classmethod
    def normalize_product(cls, value: object) -> object:
        if isinstance(value, str) and value.casefold() == "azúcar":
            return "azucar"
        return value


class MasaBaseItemRead(APIModel):
    idPrecio: int | None = None
    precio_gramo: float = Field(ge=0)
    producto: str
    cantidad: int = Field(ge=5, le=1000)
    total: float = Field(ge=0)


class MasaBaseCreate(APIModel):
    estado: bool = True
    list_items: list[MasaBaseItemCreate] = Field(min_length=1)


class MasaBaseRead(APIModel):
    idMasaBase: int
    estado: bool
    list_items: list[MasaBaseItemRead]


class MasaBaseUpdate(APIModel):
    estado: bool = True
    list_items: list[MasaBaseItemCreate] = Field(
        default_factory=list, min_length=1
    )


class MasaBaseCreated(MasaBaseRead):
    cantidad_total: int = Field(ge=0)
    total: float = Field(ge=0)
