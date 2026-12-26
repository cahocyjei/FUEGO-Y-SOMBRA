from dataclasses import dataclass
from typing import Any, Callable

import psycopg
from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel

from app.db.dependencies import get_db, require_permission
from app.repositories.base import Resource
from app.services.resources import ResourceService


CreateHandler = Callable[
    [psycopg.Connection, BaseModel],
    dict[str, Any],
]

UpdateHandler = Callable[
    [psycopg.Connection, int, BaseModel],
    dict[str, Any],
]


@dataclass(frozen=True)
class CrudDefinition:
    path: str
    tag: str
    resource: Resource
    create_schema: type[BaseModel]
    read_schema: type[BaseModel]
    create_handler: CreateHandler | None = None
    create_response_schema: type[BaseModel] | None = None
    update_schema: type[BaseModel] | None = None
    update_handler: UpdateHandler | None = None


def build_crud_router(definition: CrudDefinition) -> APIRouter:
    router = APIRouter(prefix=f"/{definition.path}", tags=[definition.tag])
    public_read = definition.path in {
        "productos",
        "precios",
        "nombres-pizza",
        "tamanos",
        "pizzas",
    }

    def list_records(
        connection: psycopg.Connection = Depends(get_db),
        _principal=None if public_read else require_permission("LEER"),
    ) -> list[dict[str, Any]]:
        return ResourceService(connection, definition.resource).list()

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
        _principal=None if public_read else require_permission("LEER"),
    ) -> dict[str, Any]:
        return ResourceService(connection, definition.resource).get(record_id)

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
        _principal=require_permission("CREAR"),
    ) -> dict[str, Any]:
        if definition.create_handler is not None:
            return definition.create_handler(connection, payload)

        return ResourceService(connection, definition.resource).create(
            payload.model_dump()
        )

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
        _principal=require_permission("ACTUALIZAR"),
    ) -> dict[str, Any]:
        if definition.update_handler is not None:
            return definition.update_handler(connection, record_id, payload)
        return ResourceService(connection, definition.resource).update(
            record_id, payload.model_dump()
        )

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
        _principal=require_permission("ELIMINAR"),
    ) -> Response:
        ResourceService(connection, definition.resource).delete(record_id)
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
