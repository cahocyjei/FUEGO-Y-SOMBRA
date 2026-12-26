from typing import Any

import psycopg
from fastapi import APIRouter, Depends, status

from app.core.security import AuthenticatedUser
from app.db.dependencies import get_db, require_permission
from app.schemas.resources import PedidoCreate, PedidoEstadoUpdate
from app.services.orders import OrderService


router = APIRouter(prefix="/pedidos", tags=["Pedidos"])


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_order(
    payload: PedidoCreate,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("CREAR_PEDIDO"),
) -> dict[str, Any]:
    return OrderService(connection).create(principal.idUsuario, payload)


@router.get("/")
def list_orders(
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("VER_PEDIDOS"),
) -> list[dict[str, Any]]:
    return OrderService(connection).list_for_user(
        role=principal.role,
        user_id=principal.idUsuario,
    )


@router.get("/{order_id}")
def get_order(
    order_id: int,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("VER_PEDIDOS"),
) -> dict[str, Any]:
    return OrderService(connection).get_for_user(
        order_id,
        role=principal.role,
        user_id=principal.idUsuario,
    )


@router.patch("/{order_id}/estado")
def update_order_state(
    order_id: int,
    payload: PedidoEstadoUpdate,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("ACTUALIZAR_ESTADO"),
) -> dict[str, Any]:
    return OrderService(connection).update_state(
        order_id,
        role=principal.role,
        new_state=payload.estado,
    )
