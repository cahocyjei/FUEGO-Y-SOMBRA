from typing import Any

import pyodbc
from fastapi import APIRouter, Depends, HTTPException

from app.db.dependencies import get_db
from app.schemas.resources import PizzaCalculation, PizzaRead
from app.services.pizza_pricing import PizzaPricingService


router = APIRouter(prefix="/pizzas", tags=["Pizzas"])


@router.post("/calcular", response_model=PizzaRead)
def calculate_pizza_price(
    data: PizzaCalculation,
    connection: pyodbc.Connection = Depends(get_db),
) -> dict[str, Any]:
    record = PizzaPricingService(connection).calculate(data)
    if record is None:
        raise HTTPException(status_code=404, detail="Pizza not found")
    return record
