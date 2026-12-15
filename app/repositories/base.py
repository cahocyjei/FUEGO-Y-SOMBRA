from dataclasses import dataclass
from typing import Any, Mapping

import pyodbc


@dataclass(frozen=True)
class Resource:
    table: str
    primary_key: str
    columns: tuple[str, ...]


class BaseRepository:
    def __init__(self, connection: pyodbc.Connection, resource: Resource):
        self.connection = connection
        self.resource = resource

    def create(self, values: Mapping[str, Any]) -> int:
        self._validate_columns(values)
        columns = self.resource.columns
        placeholders = ", ".join("?" for _ in columns)
        names = ", ".join(columns)
        cursor = self.connection.cursor()
        cursor.execute(
            f"""
            INSERT INTO dbo.{self.resource.table} ({names})
            OUTPUT INSERTED.{self.resource.primary_key}
            VALUES ({placeholders})
            """,
            tuple(values[column] for column in columns),
        )
        result = cursor.fetchone()
        if result is None:
            raise RuntimeError("The database did not return the created record ID")
        self.connection.commit()
        return int(result[0])

    def get_by_id(self, entity_id: int) -> dict[str, Any] | None:
        cursor = self.connection.cursor()
        cursor.execute(
            f"SELECT * FROM dbo.{self.resource.table} "
            f"WHERE {self.resource.primary_key} = ?",
            (entity_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))

    def get_all(self) -> list[dict[str, Any]]:
        cursor = self.connection.cursor()
        cursor.execute(
            f"SELECT * FROM dbo.{self.resource.table} "
            f"ORDER BY {self.resource.primary_key}"
        )
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def update(self, entity_id: int, values: Mapping[str, Any]) -> bool:
        self._validate_columns(values)
        assignments = ", ".join(f"{column} = ?" for column in self.resource.columns)
        cursor = self.connection.cursor()
        cursor.execute(
            f"UPDATE dbo.{self.resource.table} SET {assignments} "
            f"WHERE {self.resource.primary_key} = ?",
            tuple(values[column] for column in self.resource.columns) + (entity_id,),
        )
        self.connection.commit()
        return cursor.rowcount > 0

    def delete(self, entity_id: int) -> bool:
        cursor = self.connection.cursor()
        cursor.execute(
            f"DELETE FROM dbo.{self.resource.table} "
            f"WHERE {self.resource.primary_key} = ?",
            (entity_id,),
        )
        self.connection.commit()
        return cursor.rowcount > 0

    def _validate_columns(self, values: Mapping[str, Any]) -> None:
        if set(values) != set(self.resource.columns):
            raise ValueError("Values must match the configured resource columns")
