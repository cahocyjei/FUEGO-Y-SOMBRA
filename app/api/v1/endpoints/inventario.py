from typing import Any

import psycopg
from fastapi import APIRouter, Depends, HTTPException

from app.db.dependencies import get_db, require_permission
from app.schemas.resources import InventarioRead, StockRecalculation
from app.services.inventory import InventoryService


router = APIRouter(prefix="/inventario", tags=["Inventario"])


@router.post("/stock/{product_id}/recalcular", response_model=InventarioRead)
def recalculate_stock(
    product_id: int,
    data: StockRecalculation,
    connection: psycopg.Connection = Depends(get_db),
    _principal=require_permission("ACTUALIZAR"),
) -> dict[str, Any]:
    record = InventoryService(connection).recalculate_stock(
        product_id, data.fecha, data.idInventario
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Inventory record not found")
    return record
