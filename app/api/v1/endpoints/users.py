from typing import Any

import psycopg
from fastapi import APIRouter, Depends, status

from app.db.dependencies import (
    AuthenticatedUser,
    authenticate,
    get_db,
    require_permission,
)
from app.schemas.resources import (
    AdminCreate,
    DatosUsuario,
    RefreshTokenRequest,
    SuperAdminPasswordUpdate,
    UserCreate,
    UserLogin,
    UserRead,
    UserRoleUpdate,
)
from app.services.users import UserService


router = APIRouter(prefix="/usuarios", tags=["Usuarios"])


@router.post(
    "/registro",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    payload: UserCreate,
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, Any]:
    return UserService(connection).register(payload)


@router.post("/login", response_model=UserRead)
def login_user(
    payload: UserLogin,
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, Any]:
    return UserService(connection).login(payload)


@router.post("/refresh")
def refresh_user_token(
    payload: RefreshTokenRequest,
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, str]:
    return UserService(connection).refresh(payload.refresh_token)


@router.patch("/{user_id}/role", response_model=UserRead)
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    connection: psycopg.Connection = Depends(get_db),
    _principal: AuthenticatedUser = require_permission("GESTIONAR_USUARIOS"),
) -> dict[str, Any]:
    return UserService(connection).update_role(user_id, payload)


@router.patch("/{user_id}/datos")
def update_user_data(
    user_id: int,
    payload: DatosUsuario,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = Depends(authenticate),
) -> dict[str, Any]:
    return UserService(connection).update_profile(user_id, payload, principal)


@router.post(
    "/admin",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def create_admin(
    payload: AdminCreate,
    connection: psycopg.Connection = Depends(get_db),
    _principal: AuthenticatedUser = require_permission("GESTIONAR_USUARIOS"),
) -> dict[str, Any]:
    return UserService(connection).create_admin(payload)


@router.put("/super-admin/password", response_model=UserRead)
def update_superadmin_password(
    payload: SuperAdminPasswordUpdate,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("ACTUALIZAR"),
) -> dict[str, Any]:
    return UserService(connection).update_admin_password(payload, principal)
