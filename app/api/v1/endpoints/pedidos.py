from decimal import Decimal, ROUND_HALF_UP
from typing import Any

import pyodbc
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import AuthenticatedUser, require_roles
from app.db.dependencies import get_db
from app.schemas.resources import PedidoCreate, PedidoEstadoUpdate


router = APIRouter(prefix="/pedidos", tags=["Pedidos"])

TRANSITIONS = {
    "staff": {
        "pendiente": "preparando",
        "preparando": "listo",
    },
    "delivery": {
        "listo": "en_camino",
        "en_camino": "entregado",
    },
}


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_order(
    payload: PedidoCreate,
    connection: pyodbc.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_roles("customer", "admin"),
) -> dict[str, Any]:
    cursor = connection.cursor()
    subtotal = Decimal("0")
    items: list[tuple[int, int, Decimal]] = []
    for item in payload.items:
        cursor.execute("SELECT precioVenta FROM dbo.Pizza WHERE idPizza = ?", (item.idPizza,))
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail=f"Pizza {item.idPizza} no encontrada")
        price = Decimal(str(row[0])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        line_subtotal = price * item.cantidad
        subtotal += line_subtotal
        items.append((item.idPizza, item.cantidad, price))

    impuesto = (subtotal * Decimal("0.19")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    descuento = Decimal("0")
    total = (subtotal + impuesto - descuento).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    cursor.execute(
        """
        INSERT INTO dbo.Pedido (idUsuario, estado, subtotal, impuesto, descuento, total)
        OUTPUT INSERTED.idPedido
        VALUES (?, 'pendiente', ?, ?, ?, ?)
        """,
        (principal.idUsuario, subtotal, impuesto, descuento, total),
    )
    row = cursor.fetchone()
    if row is None:
        raise RuntimeError("La base de datos no devolvio el pedido")
    order_id = int(row[0])
    for pizza_id, quantity, price in items:
        line_subtotal = price * quantity
        cursor.execute(
            """
            INSERT INTO dbo.PedidoDetalle (idPedido, idPizza, cantidad, precio_unitario, subtotal)
            VALUES (?, ?, ?, ?, ?)
            """,
            (order_id, pizza_id, quantity, price, line_subtotal),
        )
    connection.commit()
    return {
        "idPedido": order_id,
        "idUsuario": principal.idUsuario,
        "estado": "pendiente",
        "subtotal": float(subtotal),
        "impuesto": float(impuesto),
        "descuento": float(descuento),
        "total": float(total),
    }


@router.get("/")
def list_orders(
    connection: pyodbc.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_roles("customer", "staff", "delivery", "admin"),
) -> list[dict[str, Any]]:
    cursor = connection.cursor()
    if principal.role in {"admin", "staff"}:
        cursor.execute("SELECT idPedido, idUsuario, estado, subtotal, impuesto, descuento, total FROM dbo.Pedido ORDER BY idPedido DESC")
    elif principal.role == "delivery":
        cursor.execute(
            "SELECT idPedido, idUsuario, estado, subtotal, impuesto, descuento, total FROM dbo.Pedido WHERE estado IN ('listo','en_camino','entregado') ORDER BY idPedido DESC"
        )
    else:
        cursor.execute(
            "SELECT idPedido, idUsuario, estado, subtotal, impuesto, descuento, total FROM dbo.Pedido WHERE idUsuario = ? ORDER BY idPedido DESC",
            (principal.idUsuario,),
        )
    return [
        {
            "idPedido": int(row[0]),
            "idUsuario": int(row[1]),
            "estado": row[2],
            "subtotal": float(row[3]),
            "impuesto": float(row[4]),
            "descuento": float(row[5]),
            "total": float(row[6]),
        }
        for row in cursor.fetchall()
    ]


@router.get("/{order_id}")
def get_order(
    order_id: int,
    connection: pyodbc.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_roles("customer", "staff", "delivery", "admin"),
) -> dict[str, Any]:
    cursor = connection.cursor()
    cursor.execute("SELECT idPedido, idUsuario, estado, subtotal, impuesto, descuento, total FROM dbo.Pedido WHERE idPedido = ?", (order_id,))
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    if principal.role == "customer" and int(row[1]) != principal.idUsuario:
        raise HTTPException(status_code=403, detail="No puedes consultar pedidos de otro cliente")
    if principal.role == "delivery" and row[2] not in {"listo", "en_camino", "entregado"}:
        raise HTTPException(status_code=403, detail="Este pedido no esta disponible para reparto")
    return {
        "idPedido": int(row[0]),
        "idUsuario": int(row[1]),
        "estado": row[2],
        "subtotal": float(row[3]),
        "impuesto": float(row[4]),
        "descuento": float(row[5]),
        "total": float(row[6]),
    }


@router.patch("/{order_id}/estado")
def update_order_state(
    order_id: int,
    payload: PedidoEstadoUpdate,
    connection: pyodbc.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_roles("staff", "delivery", "admin"),
) -> dict[str, Any]:
    cursor = connection.cursor()
    cursor.execute("SELECT estado FROM dbo.Pedido WHERE idPedido = ?", (order_id,))
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    current = str(row[0])
    if principal.role == "admin":
        allowed = True
    else:
        allowed = TRANSITIONS.get(principal.role, {}).get(current) == payload.estado
    if not allowed:
        raise HTTPException(status_code=409, detail=f"Transicion invalida de {current} a {payload.estado}")
    cursor.execute("UPDATE dbo.Pedido SET estado = ? WHERE idPedido = ?", (payload.estado, order_id))
    connection.commit()
    return {"idPedido": order_id, "estado": payload.estado}
