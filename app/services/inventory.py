from datetime import date
from typing import Any

import psycopg

from app.repositories.base import BaseRepository
from app.repositories.inventory import InventoryRepository
from app.repositories.resources import INVENTARIO
from app.services.errors import NotFoundError


class InventoryService:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def recalculate_stock(
        self,
        product_id: int,
        effective_date: date,
        inventory_id: int | None = None,
    ) -> dict[str, Any]:
        operations = InventoryRepository(self.connection)
        entries = float(operations.get_entry_total(product_id))
        exits = float(operations.get_exit_total(product_id))

        repository = BaseRepository(self.connection, INVENTARIO)
        values = {
            "fecha": effective_date,
            "idProducto": product_id,
            "stock": entries - exits,
        }
        if inventory_id is None:
            inventory_id = repository.create(values)
        elif not repository.update(inventory_id, values):
            raise NotFoundError("Inventory record not found")

        record = repository.get_by_id(inventory_id)
        if record is None:
            raise RuntimeError("The recalculated inventory record could not be read")
        self.connection.commit()
        return record
