from pathlib import Path

import psycopg


SCHEMA_FILE = Path(__file__).resolve().parents[2] / "schema_neon.sql"


def initialize_schema(connection: psycopg.Connection) -> None:
    schema_sql = SCHEMA_FILE.read_text(encoding="utf-8")
    connection.execute(schema_sql)
    connection.commit()
