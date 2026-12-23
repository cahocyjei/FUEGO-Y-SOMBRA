from typing import Any

import psycopg

from app.repositories.base import BaseRepository
from app.repositories.resources import COSTOS_PIZZA


class PizzaCostService:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def get_ingredients(self, cost_id: int) -> dict[str, Any] | None:
        if BaseRepository(self.connection, COSTOS_PIZZA).get_by_id(cost_id) is None:
            return None

        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT
                cp.idCostoPizza,
                np.nombre AS nombre_pizza,
                t.tamano,
                t.porciones,
                p.nombre AS ingrediente,
                p.marca,
                p.empaque,
                cp.cantidad_gramos,
                cp.total
            FROM CostoPizza AS cp
            INNER JOIN NombrePizza AS np
                ON np.idNombreP = cp.idNombreP
            INNER JOIN Tamano AS t
                ON t.idTamano = cp.idTamano
            INNER JOIN Producto AS p
                ON p.idProducto = cp.idProducto
            WHERE cp.idCostoPizza = %s
            """,
            (cost_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))
