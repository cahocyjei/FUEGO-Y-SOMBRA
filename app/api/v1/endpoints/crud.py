from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import psycopg
from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel

from app.db.dependencies import get_db, require_permission
from app.interfaces.crud import (
    CreateHandler,
    ResourceServiceFactory,
    ResourceServiceProtocol,
    UpdateHandler,
)
from app.repositories.base import Resource
from app.services.resources import ResourceService


@dataclass(frozen=True)
class EndpointDefinition:
    path: str
    methods: tuple[str, ...]
    endpoint: Callable[..., Any]
    tags: tuple[str, ...]
    name: str | None = None
    response_model: type[BaseModel] | None = None
    status_code: int = status.HTTP_200_OK


def register_endpoints(
    router: APIRouter,
    definitions: tuple[EndpointDefinition, ...],
) -> None:
    for definition in definitions:
        route_options: dict[str, Any] = {
            "methods": list(definition.methods),
            "tags": list(definition.tags),
            "name": definition.name or definition.endpoint.__name__,
            "status_code": definition.status_code,
        }
        if definition.response_model is not None:
            route_options["response_model"] = definition.response_model
        router.add_api_route(
            definition.path,
            definition.endpoint,
            **route_options,
        )


def create_resource_service(
    connection: psycopg.Connection,
    resource: Resource,
) -> ResourceServiceProtocol:
    return ResourceService(connection, resource)


@dataclass(frozen=True)
class CrudDefinition:
    path: str
    tag: str
    resource: Resource
    create_schema: type[BaseModel]
    read_schema: type[BaseModel]
    public_read: bool = False
    read_permission: str | None = "LEER"
    create_permission: str = "CREAR"
    update_permission: str = "ACTUALIZAR"
    delete_permission: str = "ELIMINAR"
    service_factory: ResourceServiceFactory = create_resource_service
    create_handler: CreateHandler | None = None
    create_response_schema: type[BaseModel] | None = None
    update_schema: type[BaseModel] | None = None
    update_handler: UpdateHandler | None = None


def build_crud_router(definition: CrudDefinition) -> APIRouter:
    router = APIRouter(prefix=f"/{definition.path}", tags=[definition.tag])

    def list_records(
        connection: psycopg.Connection = Depends(get_db),
        _principal=None
        if definition.public_read
        else require_permission(definition.read_permission or "LEER"),
    ) -> list[dict[str, Any]]:
        return definition.service_factory(
            connection, definition.resource
        ).list()

    list_records.__name__ = f"list_{definition.path.replace('-', '_')}"
    router.add_api_route(
        "/",
        list_records,
        methods=["GET"],
        response_model=list[definition.read_schema],
        name=list_records.__name__,
    )

    def get_record(
        record_id: int,
        connection: psycopg.Connection = Depends(get_db),
        _principal=None
        if definition.public_read
        else require_permission(definition.read_permission or "LEER"),
    ) -> dict[str, Any]:
        return definition.service_factory(
            connection, definition.resource
        ).get(record_id)

    get_record.__name__ = f"get_{definition.path.replace('-', '_')}"
    router.add_api_route(
        "/{record_id}",
        get_record,
        methods=["GET"],
        response_model=definition.read_schema,
        name=get_record.__name__,
    )

    def create_record(
        payload: BaseModel,
        connection: psycopg.Connection = Depends(get_db),
        _principal=require_permission(definition.create_permission),
    ) -> dict[str, Any]:
        if definition.create_handler is not None:
            return definition.create_handler(connection, payload)

        return definition.service_factory(
            connection, definition.resource
        ).create(payload.model_dump())

    create_record.__name__ = f"create_{definition.path.replace('-', '_')}"
    create_record.__annotations__["payload"] = definition.create_schema
    router.add_api_route(
        "/",
        create_record,
        methods=["POST"],
        status_code=status.HTTP_201_CREATED,
        response_model=definition.create_response_schema or definition.read_schema,
        name=create_record.__name__,
    )

    def update_record(
        record_id: int,
        payload: BaseModel,
        connection: psycopg.Connection = Depends(get_db),
        _principal=require_permission(definition.update_permission),
    ) -> dict[str, Any]:
        if definition.update_handler is not None:
            return definition.update_handler(connection, record_id, payload)
        return definition.service_factory(
            connection, definition.resource
        ).update(record_id, payload.model_dump())

    update_record.__name__ = f"update_{definition.path.replace('-', '_')}"
    update_record.__annotations__["payload"] = (
        definition.update_schema or definition.create_schema
    )
    router.add_api_route(
        "/{record_id}",
        update_record,
        methods=["PUT"],
        response_model=definition.read_schema,
        name=update_record.__name__,
    )

    def delete_record(
        record_id: int,
        connection: psycopg.Connection = Depends(get_db),
        _principal=require_permission(definition.delete_permission),
    ) -> Response:
        definition.service_factory(
            connection, definition.resource
        ).delete(record_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    delete_record.__name__ = f"delete_{definition.path.replace('-', '_')}"
    router.add_api_route(
        "/{record_id}",
        delete_record,
        methods=["DELETE"],
        status_code=status.HTTP_204_NO_CONTENT,
        response_model=None,
        name=delete_record.__name__,
    )
    return router
