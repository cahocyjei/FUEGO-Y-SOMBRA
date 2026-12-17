from typing import Any

import pyodbc
from fastapi import APIRouter, Depends, HTTPException, status

from app.db.dependencies import get_db
from app.core.config import SUPER_ADMIN_USERNAME
from app.db.dependencies import AuthenticatedUser, require_permission
from app.schemas.resources import (
    AdminCreate,
    SuperAdminPasswordUpdate,
    UserCreate,
    UserLogin,
    UserRead,
)
from app.services.passwords import hash_password, verify_password


router = APIRouter(prefix="/usuarios", tags=["Usuarios"])


def _serialize_user(row: Any) -> dict[str, Any]:
    user: dict[str, Any] = {
        "idUsuario": row[0],
        "nombre_usuario": row[1],
        "email": row[2],
        "role": row[12] if len(row) > 12 and row[12] is not None else "USER",
        "permissions": (
            list(row[13])
            if len(row) > 13 and isinstance(row[13], (list, tuple))
            else []
        ),
        "datos_usuario": None,
    }
    if row[4] is not None:
        user["datos_usuario"] = {
            "nombre": row[4],
            "documento": row[5],
            "telefono": row[6],
            "fecha_nacimiento": row[7],
            "direccion": row[8],
            "pais": row[9],
            "ciudad": row[10],
            "departamento": row[11],
        }
    return user


@router.post(
    "/registro",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    payload: UserCreate,
    connection: pyodbc.Connection = Depends(get_db),
) -> dict[str, Any]:
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT 1
        FROM dbo.Usuario
        WHERE nombre_usuario = ? OR email = ?
        """,
        (payload.nombre_usuario, payload.email),
    )
    if cursor.fetchone() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El nombre de usuario o el correo ya está registrado",
        )

    try:
        cursor.execute(
            """
            INSERT INTO dbo.Usuario (nombre_usuario, email, password_hash)
            OUTPUT INSERTED.idUsuario
            VALUES (?, ?, ?)
            """,
            (
                payload.nombre_usuario,
                payload.email,
                hash_password(payload.password),
            ),
        )
        row = cursor.fetchone()
        if row is None:
            raise RuntimeError("La base de datos no devolvió el ID del usuario")
        user_id = int(row[0])

        cursor.execute(
            """
            INSERT INTO dbo.UsuarioRol (idUsuario, idRol)
            SELECT ?, r.idRol
            FROM dbo.Rol r
            WHERE r.nombre = 'USER'
            """,
            (user_id,),
        )

        if payload.datos_usuario is not None:
            profile = payload.datos_usuario
            cursor.execute(
                """
                INSERT INTO dbo.DatosUsuario (
                    idUsuario, nombre, documento, telefono, fecha_nacimiento,
                    direccion, pais, ciudad, departamento
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    profile.nombre,
                    profile.documento,
                    profile.telefono,
                    profile.fecha_nacimiento,
                    profile.direccion,
                    profile.pais,
                    profile.ciudad,
                    profile.departamento,
                ),
            )
        connection.commit()
    except pyodbc.IntegrityError as error:
        connection.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El nombre de usuario o el correo ya está registrado",
        ) from error

    return {
        "idUsuario": user_id,
        "nombre_usuario": payload.nombre_usuario,
        "email": payload.email,
        "role": "USER",
        "permissions": ["REGISTRO", "LOGIN", "LEER"],
        "datos_usuario": (
            payload.datos_usuario.model_dump()
            if payload.datos_usuario is not None
            else None
        ),
    }


@router.post("/login", response_model=UserRead)
def login_user(
    payload: UserLogin,
    connection: pyodbc.Connection = Depends(get_db),
) -> dict[str, Any]:
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT
            u.idUsuario, u.nombre_usuario, u.email, u.password_hash,
            d.nombre, d.documento, d.telefono, d.fecha_nacimiento,
            d.direccion, d.pais, d.ciudad, d.departamento,
            r.nombre
        FROM dbo.Usuario AS u
        LEFT JOIN dbo.DatosUsuario AS d ON d.idUsuario = u.idUsuario
        LEFT JOIN dbo.UsuarioRol AS ur ON ur.idUsuario = u.idUsuario
        LEFT JOIN dbo.Rol AS r ON r.idRol = ur.idRol
        WHERE u.nombre_usuario = ?
        """,
        (payload.nombre_usuario,),
    )
    row = cursor.fetchone()
    if row is None or not verify_password(payload.password, row[3]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Nombre de usuario o contraseña incorrectos",
        )
    user = _serialize_user(row)
    role_permissions = {
        "SUPER-ADMIN": ["REGISTRO", "LOGIN", "LEER", "CREAR", "ACTUALIZAR", "ELIMINAR"],
        "ADMIN": ["LEER", "CREAR", "ACTUALIZAR", "ELIMINAR"],
        "USER": ["REGISTRO", "LOGIN", "LEER"],
    }
    user["permissions"] = role_permissions.get(str(user["role"]), [])
    return user


@router.post(
    "/admin",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def create_admin(
    payload: AdminCreate,
    connection: pyodbc.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("CREAR"),
) -> dict[str, Any]:
    if principal.role != "SUPER-ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el SUPER-ADMIN puede crear usuarios ADMIN",
        )

    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT 1
        FROM dbo.Usuario
        WHERE nombre_usuario = ? OR email = ?
        """,
        (payload.nombre_usuario, payload.email),
    )
    if cursor.fetchone() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El nombre de usuario o el correo ya está registrado",
        )

    cursor.execute(
        """
        INSERT INTO dbo.Usuario (nombre_usuario, email, password_hash)
        OUTPUT INSERTED.idUsuario
        VALUES (?, ?, ?)
        """,
        (payload.nombre_usuario, payload.email, hash_password(payload.password)),
    )
    row = cursor.fetchone()
    if row is None:
        raise RuntimeError("La base de datos no devolvió el ID del usuario")
    user_id = int(row[0])
    cursor.execute(
        """
        INSERT INTO dbo.UsuarioRol (idUsuario, idRol)
        SELECT ?, r.idRol
        FROM dbo.Rol r
        WHERE r.nombre = 'ADMIN'
        """,
        (user_id,),
    )
    connection.commit()
    return {
        "idUsuario": user_id,
        "nombre_usuario": payload.nombre_usuario,
        "email": payload.email,
        "role": "ADMIN",
        "permissions": ["LEER", "CREAR", "ACTUALIZAR", "ELIMINAR"],
        "datos_usuario": None,
    }


@router.put("/super-admin/password", response_model=UserRead)
def update_superadmin_password(
    payload: SuperAdminPasswordUpdate,
    connection: pyodbc.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("ACTUALIZAR"),
) -> dict[str, Any]:
    if principal.role != "SUPER-ADMIN" or principal.nombre_usuario != SUPER_ADMIN_USERNAME:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el SUPER-ADMIN puede actualizar su contraseña",
        )

    cursor = connection.cursor()
    cursor.execute(
        """
        UPDATE dbo.Usuario
        SET password_hash = ?
        WHERE idUsuario = ?
        """,
        (hash_password(payload.password), principal.idUsuario),
    )
    connection.commit()
    return {
        "idUsuario": principal.idUsuario,
        "nombre_usuario": principal.nombre_usuario,
        "email": "superadmin@fuegoysombra.local",
        "role": "SUPER-ADMIN",
        "permissions": [
            "REGISTRO",
            "LOGIN",
            "LEER",
            "CREAR",
            "ACTUALIZAR",
            "ELIMINAR",
        ],
        "datos_usuario": None,
    }
