from typing import Any

import psycopg
from fastapi import APIRouter, Depends, HTTPException

from app.db.dependencies import get_db, require_permission
from app.services.pizza_costs import PizzaCostService


router = APIRouter(prefix="/costos-pizza", tags=["Costos de pizza"])


@router.get("/{cost_id}/ingredientes")
def get_cost_ingredients(
    cost_id: int,
    connection: psycopg.Connection = Depends(get_db),
    _principal=require_permission("LEER"),
) -> dict[str, Any]:
    ingredients = PizzaCostService(connection).get_ingredients(cost_id)
    if ingredients is None:
        raise HTTPException(status_code=404, detail="Pizza cost not found")
    return ingredients
