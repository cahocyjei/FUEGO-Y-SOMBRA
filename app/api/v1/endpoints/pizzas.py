from typing import Any

import psycopg
from fastapi import APIRouter, Depends, HTTPException

from app.db.dependencies import get_db, require_permission
from app.schemas.resources import PizzaCalculation, PizzaRead
from app.services.pizza_pricing import PizzaPricingService


router = APIRouter(prefix="/pizzas", tags=["Pizzas"])


@router.post("/calcular", response_model=PizzaRead)
def calculate_pizza_price(
    data: PizzaCalculation,
    connection: psycopg.Connection = Depends(get_db),
    _principal=require_permission("ACTUALIZAR"),
) -> dict[str, Any]:
    record = PizzaPricingService(connection).calculate(data)
    if record is None:
        raise HTTPException(status_code=404, detail="Pizza not found")
    return record
