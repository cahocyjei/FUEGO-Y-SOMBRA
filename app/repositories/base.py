from dataclasses import dataclass
from typing import Any, Mapping

import psycopg


@dataclass(frozen=True)
class Resource:
    table: str
    primary_key: str
    columns: tuple[str, ...]


class BaseRepository:
    def __init__(self, connection: psycopg.Connection, resource: Resource):
        self.connection = connection
        self.resource = resource

    def create(self, values: Mapping[str, Any]) -> int:
        self._validate_columns(values)
        columns = self.resource.columns
        placeholders = ", ".join("%s" for _ in columns)
        names = ", ".join(columns)
        cursor = self.connection.cursor()
        cursor.execute(
            f"""
            INSERT INTO {self.resource.table} ({names})
            VALUES ({placeholders})
            RETURNING {self.resource.primary_key}
            """,
            tuple(values[column] for column in columns),
        )
        result = cursor.fetchone()
        if result is None:
            raise RuntimeError("The database did not return the created record ID")
        return int(result[0])

    def get_by_id(self, entity_id: int) -> dict[str, Any] | None:
        cursor = self.connection.cursor()
        cursor.execute(
            f"SELECT * FROM {self.resource.table} "
            f"WHERE {self.resource.primary_key} = %s",
            (entity_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return self._row_to_dict(cursor, row)

    def get_all(self) -> list[dict[str, Any]]:
        cursor = self.connection.cursor()
        cursor.execute(
            f"SELECT * FROM {self.resource.table} "
            f"ORDER BY {self.resource.primary_key}"
        )
        return [self._row_to_dict(cursor, row) for row in cursor.fetchall()]

    def update(self, entity_id: int, values: Mapping[str, Any]) -> bool:
        self._validate_columns(values)
        assignments = ", ".join(f"{column} = %s" for column in self.resource.columns)
        cursor = self.connection.cursor()
        cursor.execute(
            f"UPDATE {self.resource.table} SET {assignments} "
            f"WHERE {self.resource.primary_key} = %s",
            tuple(values[column] for column in self.resource.columns) + (entity_id,),
        )
        return cursor.rowcount > 0

    def delete(self, entity_id: int) -> bool:
        cursor = self.connection.cursor()
        cursor.execute(
            f"DELETE FROM {self.resource.table} "
            f"WHERE {self.resource.primary_key} = %s",
            (entity_id,),
        )
        return cursor.rowcount > 0

    def _validate_columns(self, values: Mapping[str, Any]) -> None:
        if set(values) != set(self.resource.columns):
            raise ValueError("Values must match the configured resource columns")

    def _row_to_dict(
        self, cursor: psycopg.Cursor[Any], row: tuple[Any, ...]
    ) -> dict[str, Any]:
        resource_columns = (self.resource.primary_key, *self.resource.columns)
        canonical_names = {column.casefold(): column for column in resource_columns}
        return {
            canonical_names.get(column[0].casefold(), column[0]): value
            for column, value in zip(cursor.description, row)
        }
