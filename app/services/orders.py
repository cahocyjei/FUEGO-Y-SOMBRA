from decimal import Decimal, ROUND_HALF_UP
from typing import Any

import psycopg

from app.repositories.orders import OrderRepository
from app.repositories.pizzas import PizzaRepository
from app.schemas.resources import PedidoCreate
from app.services.errors import ConflictError, ForbiddenError, NotFoundError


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

MONEY_QUANTUM = Decimal("0.01")


class OrderService:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection
        self.repository = OrderRepository(connection)
        self.pizza_repository = PizzaRepository(connection)

    def create(self, user_id: int, payload: PedidoCreate) -> dict[str, Any]:
        subtotal = Decimal("0")
        items: list[tuple[int, int, Decimal]] = []
        for item in payload.items:
            raw_price = self.pizza_repository.get_sale_price(item.idPizza)
            if raw_price is None:
                raise NotFoundError(f"Pizza {item.idPizza} no encontrada")
            price = Decimal(str(raw_price)).quantize(
                MONEY_QUANTUM, rounding=ROUND_HALF_UP
            )
            subtotal += price * item.cantidad
            items.append((item.idPizza, item.cantidad, price))

        tax = (subtotal * Decimal("0.19")).quantize(
            MONEY_QUANTUM, rounding=ROUND_HALF_UP
        )
        discount = Decimal("0")
        total = (subtotal + tax - discount).quantize(
            MONEY_QUANTUM, rounding=ROUND_HALF_UP
        )
        order_id = self.repository.create_order(
            user_id,
            subtotal,
            tax,
            discount,
            total,
        )
        for pizza_id, quantity, price in items:
            self.repository.create_order_detail(
                order_id,
                pizza_id,
                quantity,
                price,
                price * quantity,
            )
        self.connection.commit()
        return {
            "idPedido": order_id,
            "idUsuario": user_id,
            "estado": "pendiente",
            "subtotal": float(subtotal),
            "impuesto": float(tax),
            "descuento": float(discount),
            "total": float(total),
        }

    def list_for_user(self, *, role: str, user_id: int) -> list[dict[str, Any]]:
        return [
            self._serialize_order(order)
            for order in self.repository.list_orders(role=role, user_id=user_id)
        ]

    def get_for_user(
        self, order_id: int, *, role: str, user_id: int
    ) -> dict[str, Any]:
        order = self.repository.get_order(order_id)
        if order is None:
            raise NotFoundError("Pedido no encontrado")
        if role == "customer" and int(order["idUsuario"]) != user_id:
            raise ForbiddenError("No puedes consultar pedidos de otro cliente")
        if role == "delivery" and order["estado"] not in {
            "listo",
            "en_camino",
            "entregado",
        }:
            raise ForbiddenError("Este pedido no esta disponible para reparto")
        return self._serialize_order(order)

    def update_state(
        self, order_id: int, *, role: str, new_state: str
    ) -> dict[str, Any]:
        current_state = self.repository.get_order_state(order_id)
        if current_state is None:
            raise NotFoundError("Pedido no encontrado")

        allowed = (
            role == "admin"
            or TRANSITIONS.get(role, {}).get(current_state) == new_state
        )
        if not allowed:
            raise ConflictError(
                f"Transicion invalida de {current_state} a {new_state}"
            )
        if not self.repository.update_order_state(order_id, new_state):
            raise NotFoundError("Pedido no encontrado")
        self.connection.commit()
        return {"idPedido": order_id, "estado": new_state}

    @staticmethod
    def _serialize_order(order: dict[str, Any]) -> dict[str, Any]:
        return {
            "idPedido": int(order["idPedido"]),
            "idUsuario": int(order["idUsuario"]),
            "estado": order["estado"],
            "subtotal": float(order["subtotal"]),
            "impuesto": float(order["impuesto"]),
            "descuento": float(order["descuento"]),
            "total": float(order["total"]),
        }
