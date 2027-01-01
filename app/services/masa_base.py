from collections.abc import Mapping
from decimal import Decimal
from typing import Any

import psycopg
from psycopg.types.json import Jsonb
from pydantic import BaseModel

from app.repositories.base import BaseRepository
from app.repositories.masa_base import MasaBaseRepository
from app.repositories.resources import MASA_BASE
from app.schemas.masa_base import MasaBaseCreate, MasaBaseUpdate
from app.services.errors import ConflictError, NotFoundError


class MasaBaseService:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection
        self.masa_base_repository = MasaBaseRepository(connection)
        self.resource_repository = BaseRepository(connection, MASA_BASE)

    @staticmethod
    def calcular_total(precio_gramo: Decimal, cantidad: int) -> float:
        if cantidad < 0:
            raise ValueError("Quantity cannot be negative")
        return float(precio_gramo * cantidad)

    def _build_list_items(
        self, items: list[Mapping[str, Any]]
    ) -> list[dict[str, Any]]:
        normalized_names = tuple(
            dict.fromkeys(
                "azucar"
                if str(item["producto"]).casefold() in ("azucar", "azúcar")
                else str(item["producto"]).casefold()
                for item in items
                if str(item["producto"]).casefold() != "agua"
            )
        )
        product_prices = self.masa_base_repository.get_product_prices(
            normalized_names
        )
        calculated_items: list[dict[str, Any]] = []

        for item in items:
            original_name = str(item["producto"]).casefold()
            product_name = "azucar" if original_name == "azúcar" else original_name
            quantity = int(item["cantidad"])

            if product_name == "agua":
                calculated_items.append(
                    {
                        "idPrecio": None,
                        "precio_gramo": 0.0,
                        "producto": "agua",
                        "cantidad": quantity,
                        "total": 0.0,
                    }
                )
                continue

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
                    "precio_gramo": float(product_price.price_per_gram),
                    "producto": product_name,
                    "cantidad": quantity,
                    "total": self.calcular_total(
                        product_price.price_per_gram, quantity
                    ),
                }
            )
        return calculated_items

    def create(self, payload: MasaBaseCreate) -> dict[str, Any]:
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
        self, record_id: int, payload: MasaBaseUpdate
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
        list_items = record["list_items"]
        return {
            **record,
            "cantidad_total": sum(item["cantidad"] for item in list_items),
            "total": sum(item["total"] for item in list_items),
        }


def create_masa_base_record(
    connection: psycopg.Connection,
    payload: BaseModel,
) -> dict[str, Any]:
    data = MasaBaseCreate.model_validate(payload.model_dump())
    return MasaBaseService(connection).create(data)


def update_masa_base_record(
    connection: psycopg.Connection,
    record_id: int,
    payload: BaseModel,
) -> dict[str, Any]:
    data = MasaBaseUpdate.model_validate(payload.model_dump(exclude_unset=True))
    return MasaBaseService(connection).update(record_id, data)
