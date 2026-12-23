from typing import Any

import psycopg

from app.repositories.base import BaseRepository
from app.repositories.resources import PIZZAS
from app.schemas.resources import PizzaCalculation


class PizzaPricingService:
    def __init__(self, connection: psycopg.Connection):
        self.repository = BaseRepository(connection, PIZZAS)
        self.connection = connection

    def calculate(self, data: PizzaCalculation) -> dict[str, Any] | None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT COALESCE(SUM(total), 0)
            FROM CostoPizza
            WHERE idNombreP = %s AND idTamano = %s
            """,
            (data.idNombreP, data.idTamano),
        )
        ingredient_total = float(cursor.fetchone()[0])
        sale_price = ingredient_total * (1.0 + data.porcentajeVentCosto / 100.0)
        values = {
            "idNombreP": data.idNombreP,
            "idTamano": data.idTamano,
            "idProducto": data.idProducto,
            "cantidad_gramos": data.cantidad_gramos,
            "idGramaje": data.idGramaje,
            "total": ingredient_total,
            "porcentajeVentCosto": data.porcentajeVentCosto,
            "precioVenta": sale_price,
        }

        if data.idPizza is None:
            pizza_id = self.repository.create(values)
        else:
            if not self.repository.update(data.idPizza, values):
                return None
            pizza_id = data.idPizza

        return self.repository.get_by_id(pizza_id)
