from typing import Any

import pyodbc

from app.repositories.base import BaseRepository
from app.repositories.resources import COSTOS_PIZZA


class PizzaCostService:
    def __init__(self, connection: pyodbc.Connection):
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
            FROM dbo.CostoPizza AS cp
            INNER JOIN dbo.NombrePizza AS np
                ON np.idNombreP = cp.idNombreP
            INNER JOIN dbo.Tamano AS t
                ON t.idTamano = cp.idTamano
            INNER JOIN dbo.Producto AS p
                ON p.idProducto = cp.idProducto
            WHERE cp.idCostoPizza = ?
            """,
            (cost_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))
