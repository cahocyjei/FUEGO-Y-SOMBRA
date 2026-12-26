from collections.abc import Iterator
from typing import Callable

import psycopg
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from app.core.security import (
    AuthenticatedUser,
    bearer_scheme,
    decode_token,
)
from app.db.connection import get_connection
from app.repositories.roles import RoleRepository


def get_db() -> Iterator[psycopg.Connection]:
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.close()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    connection: psycopg.Connection = Depends(get_db),
) -> AuthenticatedUser:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Se requiere un token Bearer",
            headers={"WWW-Authenticate": "Bearer"},
        )

    claims = decode_token(credentials.credentials, "access")
    try:
        user_id = int(claims["sub"])
    except (KeyError, TypeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token sin claims requeridos",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error

    try:
        access = RoleRepository(connection).get_user_access(user_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="La cuenta no tiene una asignación de rol válida",
        ) from error
    if access is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El usuario del token ya no existe",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return AuthenticatedUser(
        idUsuario=access.idUsuario,
        nombre_usuario=access.nombre_usuario,
        role=access.role,
        permissions=access.permissions,
    )


def authenticate(
    principal: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    return principal


def require_permission(permission: str) -> Callable:
    def dependency(
        principal: AuthenticatedUser = Depends(authenticate),
    ) -> AuthenticatedUser:
        if permission not in principal.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos",
            )
        return principal

    return Depends(dependency)
