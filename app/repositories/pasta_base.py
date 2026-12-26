from collections.abc import Sequence
from typing import Any

import psycopg


class PastaBaseRepository:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def get_active_prices(
        self, product_ids: Sequence[int]
    ) -> dict[int, Any]:
        placeholders = ", ".join("%s" for _ in product_ids)
        cursor = self.connection.cursor()
        cursor.execute(
            f"""
            SELECT producto.idProducto, precio.precioGr
            FROM Producto AS producto
            LEFT JOIN LATERAL (
                SELECT precioGr
                FROM Precio
                WHERE idProducto = producto.idProducto
                    AND estado = TRUE
                ORDER BY fecha DESC, idPrecio DESC
                LIMIT 1
            ) AS precio ON TRUE
            WHERE producto.idProducto IN ({placeholders})
            """,
            tuple(product_ids),
        )
        return dict(cursor.fetchall())
