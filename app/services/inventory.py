from datetime import date
from typing import Any

import pyodbc

from app.repositories.base import BaseRepository
from app.repositories.resources import INVENTARIO


class InventoryService:
    def __init__(self, connection: pyodbc.Connection):
        self.connection = connection

    def recalculate_stock(
        self,
        product_id: int,
        effective_date: date,
        inventory_id: int | None = None,
    ) -> dict[str, Any] | None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT COALESCE(SUM(entrada), 0)
            FROM dbo.EntradaP
            WHERE idProducto = ?
            """,
            (product_id,),
        )
        entries = float(cursor.fetchone()[0])
        cursor.execute(
            """
            SELECT COALESCE(SUM(salida), 0)
            FROM dbo.SalidaP
            WHERE idProducto = ?
            """,
            (product_id,),
        )
        exits = float(cursor.fetchone()[0])

        repository = BaseRepository(self.connection, INVENTARIO)
        values = {
            "fecha": effective_date,
            "idProducto": product_id,
            "stock": entries - exits,
        }
        if inventory_id is None:
            inventory_id = repository.create(values)
        elif not repository.update(inventory_id, values):
            return None

        record = repository.get_by_id(inventory_id)
        if record is None:
            raise RuntimeError("The recalculated inventory record could not be read")
        return record
