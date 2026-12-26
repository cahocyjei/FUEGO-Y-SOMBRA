from typing import Any

import psycopg

from app.repositories.base import BaseRepository
from app.repositories.pizzas import PizzaRepository
from app.repositories.resources import PIZZAS
from app.schemas.resources import PizzaCalculation
from app.services.errors import NotFoundError


class PizzaPricingService:
    def __init__(self, connection: psycopg.Connection):
        self.repository = BaseRepository(connection, PIZZAS)
        self.pizza_repository = PizzaRepository(connection)
        self.connection = connection

    def calculate(self, data: PizzaCalculation) -> dict[str, Any]:
        ingredient_total = float(
            self.pizza_repository.get_total_cost(data.idNombreP, data.idTamano)
        )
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
                raise NotFoundError("Pizza not found")
            pizza_id = data.idPizza

        record = self.repository.get_by_id(pizza_id)
        if record is None:
            raise RuntimeError("The calculated pizza could not be read")
        self.connection.commit()
        return record
