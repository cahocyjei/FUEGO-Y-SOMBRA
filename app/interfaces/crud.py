from collections.abc import Mapping
from typing import Any, Protocol

import psycopg
from pydantic import BaseModel

from app.repositories.base import Resource


class ResourceServiceProtocol(Protocol):
    def list(self) -> list[dict[str, Any]]: ...

    def get(self, record_id: int) -> dict[str, Any]: ...

    def create(self, values: Mapping[str, Any]) -> dict[str, Any]: ...

    def update(
        self, record_id: int, values: Mapping[str, Any]
    ) -> dict[str, Any]: ...

    def delete(self, record_id: int) -> None: ...


class CreateHandler(Protocol):
    def __call__(
        self,
        connection: psycopg.Connection,
        payload: BaseModel,
    ) -> dict[str, Any]: ...


class UpdateHandler(Protocol):
    def __call__(
        self,
        connection: psycopg.Connection,
        record_id: int,
        payload: BaseModel,
    ) -> dict[str, Any]: ...


class ResourceServiceFactory(Protocol):
    def __call__(
        self,
        connection: psycopg.Connection,
        resource: Resource,
    ) -> ResourceServiceProtocol: ...
