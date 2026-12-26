from typing import Any, Mapping

import psycopg

from app.repositories.base import BaseRepository, Resource
from app.services.errors import NotFoundError


class ResourceService:
    def __init__(self, connection: psycopg.Connection, resource: Resource):
        self.connection = connection
        self.repository = BaseRepository(connection, resource)

    def list(self) -> list[dict[str, Any]]:
        return self.repository.get_all()

    def get(self, record_id: int) -> dict[str, Any]:
        record = self.repository.get_by_id(record_id)
        if record is None:
            raise NotFoundError("Record not found")
        return record

    def create(self, values: Mapping[str, Any]) -> dict[str, Any]:
        record_id = self.repository.create(values)
        record = self.repository.get_by_id(record_id)
        if record is None:
            raise RuntimeError("The created record could not be read")
        self.connection.commit()
        return record

    def update(
        self, record_id: int, values: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not self.repository.update(record_id, values):
            raise NotFoundError("Record not found")
        record = self.repository.get_by_id(record_id)
        if record is None:
            raise RuntimeError("The updated record could not be read")
        self.connection.commit()
        return record

    def delete(self, record_id: int) -> None:
        if not self.repository.delete(record_id):
            raise NotFoundError("Record not found")
        self.connection.commit()
