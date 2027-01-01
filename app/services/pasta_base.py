from collections.abc import Mapping
from decimal import Decimal
from typing import Any

import psycopg
from psycopg.types.json import Jsonb
from pydantic import BaseModel

from app.repositories.base import BaseRepository
from app.repositories.pasta_base import PastaBaseRepository
from app.repositories.resources import PASTA_BASE
from app.schemas.pasta_base import PastaBaseCreate, PastaBaseUpdate
from app.services.errors import ConflictError, NotFoundError


class PastaBaseService:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection
        self.pasta_base_repository = PastaBaseRepository(connection)
        self.resource_repository = BaseRepository(connection, PASTA_BASE)

    @staticmethod
    def calcular_total(precio_gramo: Decimal, cantidad: int) -> float:
        if cantidad < 0:
            raise ValueError("Quantity cannot be negative")
        return float(precio_gramo * cantidad)

    def _build_list_items(
        self, items: list[Mapping[str, Any]]
    ) -> list[dict[str, Any]]:
        names = tuple(
            dict.fromkeys(str(item["producto"]).casefold() for item in items)
        )
        product_prices = self.pasta_base_repository.get_product_prices(names)
        calculated_items: list[dict[str, Any]] = []

        for item in items:
            product_name = str(item["producto"]).casefold()
            quantity = int(item["cantidad"])
            matching_products = product_prices.get(product_name)
            if not matching_products:
                raise NotFoundError(f"Product {product_name!r} was not found")
            if len(matching_products) > 1:
                raise ConflictError(
                    f"Product name {product_name!r} is not unique"
                )

            product_price = matching_products[0]
            if product_price.price_id is None or product_price.price_per_gram is None:
                raise NotFoundError(
                    f"Product {product_name!r} has no active price per gram"
                )

            calculated_items.append(
                {
                    "idPrecio": product_price.price_id,
                    "producto": product_name,
                    "cantidad": quantity,
                    "total": self.calcular_total(
                        product_price.price_per_gram, quantity
                    ),
                }
            )
        return calculated_items

    def create(self, payload: PastaBaseCreate) -> dict[str, Any]:
        list_items = self._build_list_items(
            [item.model_dump() for item in payload.list_items]
        )
        record_id = self.resource_repository.create(
            {
                "estado": payload.estado,
                "list_items": Jsonb(list_items),
            }
        )
        record = self.resource_repository.get_by_id(record_id)
        if record is None:
            raise RuntimeError("The created record could not be read")
        self.connection.commit()
        return {
            **record,
            "cantidad_total": sum(item["cantidad"] for item in list_items),
            "total": sum(item["total"] for item in list_items),
        }

    def update(
        self, record_id: int, payload: PastaBaseUpdate
    ) -> dict[str, Any]:
        existing = self.resource_repository.get_by_id(record_id)
        if existing is None:
            raise NotFoundError("Record not found")

        changes = payload.model_dump(exclude_unset=True)
        persisted: dict[str, Any] = {
            "estado": changes.get("estado", existing["estado"]),
            "list_items": existing["list_items"],
        }
        if "list_items" in changes:
            persisted["list_items"] = Jsonb(
                self._build_list_items(changes["list_items"])
            )
        else:
            persisted["list_items"] = Jsonb(persisted["list_items"])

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
