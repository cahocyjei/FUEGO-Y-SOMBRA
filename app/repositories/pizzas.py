from typing import Any

import psycopg


class PizzaRepository:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def get_total_cost(self, name_id: int, size_id: int) -> Any:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT COALESCE(SUM(total), 0)
            FROM CostoPizza
            WHERE idNombreP = %s AND idTamano = %s
            """,
            (name_id, size_id),
        )
        return cursor.fetchone()[0]

    def get_sale_price(self, pizza_id: int) -> Any | None:
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT precioVenta FROM Pizza WHERE idPizza = %s",
            (pizza_id,),
        )
        row = cursor.fetchone()
        return row[0] if row is not None else None
