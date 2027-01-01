from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

import psycopg


@dataclass(frozen=True)
class ProductPrice:
    product_id: int
    price_id: int | None
    price_per_gram: Decimal | None


class PastaBaseRepository:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def get_product_prices(
        self, product_names: Sequence[str]
    ) -> dict[str, list[ProductPrice]]:
        if not product_names:
            return {}

        placeholders = ", ".join("LOWER(%s)" for _ in product_names)
        cursor = self.connection.cursor()
        cursor.execute(
            f"""
            SELECT producto.nombre, producto.idProducto,
                   precio.idPrecio, precio.precioGr
            FROM Producto AS producto
            LEFT JOIN LATERAL (
                SELECT idPrecio, precioGr
                FROM Precio
                WHERE idProducto = producto.idProducto
                    AND estado = TRUE
                ORDER BY fecha DESC, idPrecio DESC
                LIMIT 1
            ) AS precio ON TRUE
            WHERE LOWER(producto.nombre) IN ({placeholders})
            ORDER BY producto.nombre, producto.idProducto
            """,
            tuple(product_names),
        )
        prices: dict[str, list[ProductPrice]] = defaultdict(list)
        for name, product_id, price_id, price_per_gram in cursor.fetchall():
            prices[str(name).casefold()].append(
                ProductPrice(
                    product_id=int(product_id),
                    price_id=int(price_id) if price_id is not None else None,
                    price_per_gram=(
                        Decimal(str(price_per_gram))
                        if price_per_gram is not None
                        else None
                    ),
                )
            )
        return dict(prices)
