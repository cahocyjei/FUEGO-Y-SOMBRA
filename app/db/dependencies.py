from collections.abc import Iterator

import pyodbc

from app.db.connection import get_connection


def get_db() -> Iterator[pyodbc.Connection]:
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.close()
