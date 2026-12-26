from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import psycopg
from pydantic import BaseModel

from app.repositories.base import BaseRepository
from app.repositories.pasta_base import PastaBaseRepository
from app.repositories.resources import PASTA_BASE
from app.schemas.resources import PastaBaseCreate, PastaBaseUpdate
from app.services.errors import NotFoundError


@dataclass(frozen=True)
class PastaBase:
    tomate: int
    aceite: int
    azucar: int
    sal: int
    oregano: int
    ajo: int
    estado: bool = True

    def calcular_peso_y_precio(
        self,
        precios_por_producto: Mapping[int, float | None],
        cantidad_tomate: int,
        cantidad_aceite: int,
        cantidad_azucar: int,
        cantidad_sal: int,
        cantidad_oregano: int,
        cantidad_ajo: int,
    ) -> tuple[int, float]:
        cantidades = (
            cantidad_tomate,
            cantidad_aceite,
            cantidad_azucar,
            cantidad_sal,
            cantidad_oregano,
            cantidad_ajo,
        )
        if any(cantidad < 0 for cantidad in cantidades):
            raise ValueError("Ingredient quantities cannot be negative")

        product_ids = (
            self.tomate,
            self.aceite,
            self.azucar,
            self.sal,
            self.oregano,
            self.ajo,
        )
        unique_product_ids = dict.fromkeys(product_ids)
        for product_id in unique_product_ids:
            if product_id not in precios_por_producto:
                raise LookupError(f"Product {product_id} was not found")
            if precios_por_producto[product_id] is None:
                raise LookupError(
                    f"Product {product_id} has no active price per gram"
                )

        prices = tuple(precios_por_producto[product_id] for product_id in product_ids)
        peso_total = sum(cantidades)
        precio_total = float(
            sum(
                cantidad * precio
                for cantidad, precio in zip(cantidades, prices)
                if precio is not None
            )
        )
        return peso_total, precio_total


class PastaBaseService:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection
        self.pasta_base_repository = PastaBaseRepository(connection)
        self.resource_repository = BaseRepository(connection, PASTA_BASE)

    def create(self, payload: PastaBaseCreate) -> dict[str, Any]:
        product_ids = tuple(
            dict.fromkeys(
                (
                    payload.tomate,
                    payload.aceite,
                    payload.azucar,
                    payload.sal,
                    payload.oregano,
                    payload.ajo,
                )
            )
        )
        prices = self.pasta_base_repository.get_active_prices(product_ids)
        pasta_base = PastaBase(
            tomate=payload.tomate,
            aceite=payload.aceite,
            azucar=payload.azucar,
            sal=payload.sal,
            oregano=payload.oregano,
            ajo=payload.ajo,
            estado=True,
        )
        try:
            peso_total, precio_total = pasta_base.calcular_peso_y_precio(
                prices,
                cantidad_tomate=payload.cantidad_tomate,
                cantidad_aceite=payload.cantidad_aceite,
                cantidad_azucar=payload.cantidad_azucar,
                cantidad_sal=payload.cantidad_sal,
                cantidad_oregano=payload.cantidad_oregano,
                cantidad_ajo=payload.cantidad_ajo,
            )
        except LookupError as error:
            raise NotFoundError(str(error)) from error

        record_id = self.resource_repository.create(
            {
                "tomate": payload.tomate,
                "aceite": payload.aceite,
                "azucar": payload.azucar,
                "sal": payload.sal,
                "oregano": payload.oregano,
                "ajo": payload.ajo,
                "estado": True,
                "cantidad_tomate": payload.cantidad_tomate,
                "cantidad_aceite": payload.cantidad_aceite,
                "cantidad_azucar": payload.cantidad_azucar,
                "cantidad_sal": payload.cantidad_sal,
                "cantidad_oregano": payload.cantidad_oregano,
                "cantidad_ajo": payload.cantidad_ajo,
                "peso_total": peso_total,
                "precio_total": precio_total,
            }
        )
        record = self.resource_repository.get_by_id(record_id)
        if record is None:
            raise RuntimeError("The created record could not be read")
        self.connection.commit()
        return {
            **record,
            "cantidad_tomate": payload.cantidad_tomate,
            "cantidad_aceite": payload.cantidad_aceite,
            "cantidad_azucar": payload.cantidad_azucar,
            "cantidad_sal": payload.cantidad_sal,
            "cantidad_oregano": payload.cantidad_oregano,
            "cantidad_ajo": payload.cantidad_ajo,
            "peso_total": peso_total,
            "precio_total": precio_total,
        }

    def update(
        self, record_id: int, payload: PastaBaseUpdate
    ) -> dict[str, Any]:
        existing = self.resource_repository.get_by_id(record_id)
        if existing is None:
            raise NotFoundError("Record not found")

        changes = payload.model_dump(exclude_unset=True)
        values = {**existing, **changes}

        quantity_fields = (
            "cantidad_tomate",
            "cantidad_aceite",
            "cantidad_azucar",
            "cantidad_sal",
            "cantidad_oregano",
            "cantidad_ajo",
        )
        quantities = tuple(int(values.get(field, 0) or 0) for field in quantity_fields)
        product_ids = tuple(
            dict.fromkeys(
                (
                    values["tomate"],
                    values["aceite"],
                    values["azucar"],
                    values["sal"],
                    values["oregano"],
                    values["ajo"],
                )
            )
        )
        prices = self.pasta_base_repository.get_active_prices(product_ids)
        pasta_base = PastaBase(
            tomate=int(values["tomate"]),
            aceite=int(values["aceite"]),
            azucar=int(values["azucar"]),
            sal=int(values["sal"]),
            oregano=int(values["oregano"]),
            ajo=int(values["ajo"]),
            estado=bool(values["estado"]),
        )
        try:
            peso_total, precio_total = pasta_base.calcular_peso_y_precio(
                prices,
                cantidad_tomate=quantities[0],
                cantidad_aceite=quantities[1],
                cantidad_azucar=quantities[2],
                cantidad_sal=quantities[3],
                cantidad_oregano=quantities[4],
                cantidad_ajo=quantities[5],
            )
        except LookupError as error:
            raise NotFoundError(str(error)) from error

        persisted = {
            "tomate": values["tomate"],
            "aceite": values["aceite"],
            "azucar": values["azucar"],
            "sal": values["sal"],
            "oregano": values["oregano"],
            "ajo": values["ajo"],
            "estado": values["estado"],
            "cantidad_tomate": quantities[0],
            "cantidad_aceite": quantities[1],
            "cantidad_azucar": quantities[2],
            "cantidad_sal": quantities[3],
            "cantidad_oregano": quantities[4],
            "cantidad_ajo": quantities[5],
            "peso_total": peso_total,
            "precio_total": precio_total,
        }
        if not self.resource_repository.update(record_id, persisted):
            raise NotFoundError("Record not found")
        record = self.resource_repository.get_by_id(record_id)
        if record is None:
            raise RuntimeError("The updated record could not be read")
        self.connection.commit()
        return record


def create_pasta_base_record(
    connection: psycopg.Connection,
    payload: BaseModel,
) -> dict[str, Any]:
    data = PastaBaseCreate.model_validate(payload.model_dump())
    return PastaBaseService(connection).create(data)


def update_pasta_base_record(
    connection: psycopg.Connection,
    record_id: int,
    payload: BaseModel,
) -> dict[str, Any]:
    data = PastaBaseUpdate.model_validate(payload.model_dump(exclude_unset=True))
    return PastaBaseService(connection).update(record_id, data)
