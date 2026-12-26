from decimal import Decimal
from typing import Any

import psycopg


class OrderRepository:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def create_order(
        self,
        user_id: int,
        subtotal: Decimal,
        tax: Decimal,
        discount: Decimal,
        total: Decimal,
    ) -> int:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO Pedido (idUsuario, estado, subtotal, impuesto, descuento, total)
            VALUES (%s, 'pendiente', %s, %s, %s, %s)
            RETURNING idPedido
            """,
            (user_id, subtotal, tax, discount, total),
        )
        row = cursor.fetchone()
        if row is None:
            raise RuntimeError("The database did not return the created order ID")
        return int(row[0])

    def create_order_detail(
        self,
        order_id: int,
        pizza_id: int,
        quantity: int,
        unit_price: Decimal,
        subtotal: Decimal,
    ) -> None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO PedidoDetalle (
                idPedido, idPizza, cantidad, precio_unitario, subtotal
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (order_id, pizza_id, quantity, unit_price, subtotal),
        )

    def list_orders(
        self, *, role: str, user_id: int
    ) -> list[dict[str, Any]]:
        cursor = self.connection.cursor()
        if role in {"admin", "staff"}:
            cursor.execute(
                """
                SELECT idPedido, idUsuario, estado, subtotal, impuesto, descuento, total
                FROM Pedido
                ORDER BY idPedido DESC
                """
            )
        elif role == "delivery":
            cursor.execute(
                """
                SELECT idPedido, idUsuario, estado, subtotal, impuesto, descuento, total
                FROM Pedido
                WHERE estado IN ('listo', 'en_camino', 'entregado')
                ORDER BY idPedido DESC
                """
            )
        else:
            cursor.execute(
                """
                SELECT idPedido, idUsuario, estado, subtotal, impuesto, descuento, total
                FROM Pedido
                WHERE idUsuario = %s
                ORDER BY idPedido DESC
                """,
                (user_id,),
            )
        return [self._row_to_dict(cursor, row) for row in cursor.fetchall()]

    def get_order(self, order_id: int) -> dict[str, Any] | None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT idPedido, idUsuario, estado, subtotal, impuesto, descuento, total
            FROM Pedido
            WHERE idPedido = %s
            """,
            (order_id,),
        )
        row = cursor.fetchone()
        return self._row_to_dict(cursor, row) if row is not None else None

    def get_order_state(self, order_id: int) -> str | None:
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT estado FROM Pedido WHERE idPedido = %s",
            (order_id,),
        )
        row = cursor.fetchone()
        return str(row[0]) if row is not None else None

    def update_order_state(self, order_id: int, state: str) -> bool:
        cursor = self.connection.cursor()
        cursor.execute(
            "UPDATE Pedido SET estado = %s WHERE idPedido = %s",
            (state, order_id),
        )
        return cursor.rowcount > 0

    @staticmethod
    def _row_to_dict(cursor: psycopg.Cursor[Any], row: tuple[Any, ...]) -> dict[str, Any]:
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))
