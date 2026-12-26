from typing import Any

import psycopg

from app.repositories.pizza_costs import PizzaCostRepository
from app.services.errors import NotFoundError


class PizzaCostService:
    def __init__(self, connection: psycopg.Connection):
        self.repository = PizzaCostRepository(connection)

    def get_ingredients(self, cost_id: int) -> dict[str, Any]:
        ingredients = self.repository.get_ingredients(cost_id)
        if ingredients is None:
            raise NotFoundError("Pizza cost not found")
        return ingredients
