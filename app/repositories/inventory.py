from typing import Any

import psycopg


class InventoryRepository:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def get_entry_total(self, product_id: int) -> Any:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT COALESCE(SUM(entrada), 0)
            FROM EntradaP
            WHERE idProducto = %s
            """,
            (product_id,),
        )
        return cursor.fetchone()[0]

    def get_exit_total(self, product_id: int) -> Any:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT COALESCE(SUM(salida), 0)
            FROM SalidaP
            WHERE idProducto = %s
            """,
            (product_id,),
        )
        return cursor.fetchone()[0]
