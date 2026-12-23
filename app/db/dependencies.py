from collections.abc import Iterator
from typing import Callable

import psycopg
from fastapi import Depends

from app.core.security import AuthenticatedUser, get_current_user, require_roles
from app.db.connection import get_connection


def get_db() -> Iterator[psycopg.Connection]:
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.close()


def authenticate(
    principal: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    return principal
def require_permission(permission: str) -> Callable:
    def dependency(principal: AuthenticatedUser = Depends(authenticate)) -> AuthenticatedUser:
        if principal.role != "admin":
            if permission not in principal.permissions:
                from fastapi import HTTPException, status
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes permisos")
        return principal
    return Depends(dependency)
