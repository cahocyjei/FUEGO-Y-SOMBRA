from typing import Any

import psycopg
from fastapi import APIRouter, Depends, HTTPException, status

from app.db.dependencies import get_db
from app.core.config import SUPER_ADMIN_USERNAME
from app.db.dependencies import AuthenticatedUser, authenticate, require_permission
from app.core.security import create_access_token, create_refresh_token, decode_token
from hashlib import sha256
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
from app.services.passwords import hash_password, verify_password


router = APIRouter(prefix="/usuarios", tags=["Usuarios"])


def _serialize_user(row: Any) -> dict[str, Any]:
    stored_role = row[12] if len(row) > 12 and row[12] is not None else "customer"
    normalized_role = str(stored_role).strip().casefold()
    role = {
        "super-admin": "admin",
        "user": "customer",
    }.get(normalized_role, normalized_role)
    if role not in {"customer", "staff", "delivery", "admin"}:
        role = "customer"
    user: dict[str, Any] = {
        "idUsuario": row[0],
        "nombre_usuario": row[1],
        "email": row[2],
        "role": role,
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
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, Any]:
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT 1
        FROM Usuario
        WHERE nombre_usuario = %s OR email = %s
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
            INSERT INTO Usuario (nombre_usuario, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING idUsuario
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
            INSERT INTO UsuarioRol (idUsuario, idRol)
            SELECT %s, r.idRol
            FROM Rol r
            WHERE r.nombre = 'customer'
            ON CONFLICT (idUsuario, idRol) DO NOTHING
            """,
            (user_id,),
        )

        if payload.datos_usuario is not None:
            profile = payload.datos_usuario
            cursor.execute(
                """
                INSERT INTO DatosUsuario (
                    idUsuario, nombre, documento, telefono, fecha_nacimiento,
                    direccion, pais, ciudad, departamento
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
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
    except psycopg.IntegrityError as error:
        connection.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El nombre de usuario o el correo ya está registrado",
        ) from error

    return {
        "idUsuario": user_id,
        "nombre_usuario": payload.nombre_usuario,
        "email": payload.email,
        "role": "customer",
        "permissions": ["REGISTRO", "LOGIN", "LEER_MENU", "CREAR_PEDIDO", "VER_PEDIDOS"],
        "datos_usuario": (
            payload.datos_usuario.model_dump()
            if payload.datos_usuario is not None
            else None
        ),
    }


@router.post("/login", response_model=UserRead)
def login_user(
    payload: UserLogin,
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, Any]:
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT
            u.idUsuario, u.nombre_usuario, u.email, u.password_hash,
            d.nombre, d.documento, d.telefono, d.fecha_nacimiento,
            d.direccion, d.pais, d.ciudad, d.departamento,
            r.nombre
        FROM Usuario AS u
        LEFT JOIN DatosUsuario AS d ON d.idUsuario = u.idUsuario
        LEFT JOIN UsuarioRol AS ur ON ur.idUsuario = u.idUsuario
        LEFT JOIN Rol AS r ON r.idRol = ur.idRol
        WHERE u.nombre_usuario = %s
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
        "customer": ["REGISTRO", "LOGIN", "LEER_MENU", "CREAR_PEDIDO", "VER_PEDIDOS"],
        "staff": ["LEER_MENU", "VER_PEDIDOS", "ACTUALIZAR_ESTADO"],
        "delivery": ["VER_PEDIDOS", "ACTUALIZAR_ESTADO"],
        "admin": ["GESTIONAR_USUARIOS", "GESTIONAR_MENU", "VER_PEDIDOS", "ACTUALIZAR_ESTADO"],
    }
    user["permissions"] = role_permissions.get(str(user["role"]), [])
    access_token, _ = create_access_token(int(row[0]), str(user["role"]))
    refresh_token, refresh_expires = create_refresh_token(int(row[0]), str(user["role"]))
    cursor.execute(
        """
        INSERT INTO RefreshToken (idUsuario, token_hash, expires_at)
        VALUES (%s, %s, %s)
        """,
        (int(row[0]), sha256(refresh_token.encode()).hexdigest(), refresh_expires),
    )
    connection.commit()
    user["access_token"] = access_token
    user["refresh_token"] = refresh_token
    return user


@router.post("/refresh")
def refresh_user_token(
    payload: RefreshTokenRequest,
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, str]:
    claims = decode_token(payload.refresh_token, "refresh")
    token_hash = sha256(payload.refresh_token.encode()).hexdigest()
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT rt.idUsuario, rt.expires_at, rt.revoked_at,
               r.nombre
        FROM RefreshToken rt
        JOIN Usuario u ON u.idUsuario = rt.idUsuario
        JOIN UsuarioRol ur ON ur.idUsuario = u.idUsuario
        JOIN Rol r ON r.idRol = ur.idRol
        WHERE rt.token_hash = %s
        """,
        (token_hash,),
    )
    row = cursor.fetchone()
    if row is None or row[2] is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token revocado")
    user_id = int(claims["sub"])
    if int(row[0]) != user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token invalido")

    role = str(row[3])
    cursor.execute("UPDATE RefreshToken SET revoked_at = CURRENT_TIMESTAMP WHERE token_hash = %s", (token_hash,))
    access_token, _ = create_access_token(user_id, role)
    refresh_token, refresh_expires = create_refresh_token(user_id, role)
    cursor.execute(
        "INSERT INTO RefreshToken (idUsuario, token_hash, expires_at) VALUES (%s, %s, %s)",
        (user_id, sha256(refresh_token.encode()).hexdigest(), refresh_expires),
    )
    connection.commit()
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}


@router.patch("/{user_id}/role", response_model=UserRead)
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    connection: psycopg.Connection = Depends(get_db),
    _principal: AuthenticatedUser = require_permission("GESTIONAR_USUARIOS"),
) -> dict[str, Any]:
    cursor = connection.cursor()
    cursor.execute("DELETE FROM UsuarioRol WHERE idUsuario = %s", (user_id,))
    cursor.execute(
        """
        INSERT INTO UsuarioRol (idUsuario, idRol)
        SELECT %s, idRol FROM Rol WHERE nombre = %s
        ON CONFLICT (idUsuario, idRol) DO NOTHING
        """,
        (user_id, payload.role),
    )
    connection.commit()
    cursor.execute("SELECT idUsuario, nombre_usuario, email FROM Usuario WHERE idUsuario = %s", (user_id,))
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return {"idUsuario": int(row[0]), "nombre_usuario": row[1], "email": row[2], "role": payload.role, "permissions": [], "datos_usuario": None}


@router.patch("/{user_id}/datos")
def update_user_data(
    user_id: int,
    payload: DatosUsuario,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = Depends(authenticate),
) -> dict[str, Any]:
    if principal.role != "admin" and principal.idUsuario != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para actualizar los datos de este usuario",
        )

    cursor = connection.cursor()
    cursor.execute(
        "SELECT idUsuario FROM Usuario WHERE idUsuario = %s",
        (user_id,),
    )
    if cursor.fetchone() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")

    cursor.execute(
        """
        INSERT INTO DatosUsuario (
            idUsuario, nombre, documento, telefono, fecha_nacimiento,
            direccion, pais, ciudad, departamento
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (idUsuario) DO UPDATE SET
            nombre = EXCLUDED.nombre,
            documento = EXCLUDED.documento,
            telefono = EXCLUDED.telefono,
            fecha_nacimiento = EXCLUDED.fecha_nacimiento,
            direccion = EXCLUDED.direccion,
            pais = EXCLUDED.pais,
            ciudad = EXCLUDED.ciudad,
            departamento = EXCLUDED.departamento
        """,
        (
            user_id,
            payload.nombre,
            payload.documento,
            payload.telefono,
            payload.fecha_nacimiento,
            payload.direccion,
            payload.pais,
            payload.ciudad,
            payload.departamento,
        ),
    )
    connection.commit()
    return {
        "idUsuario": user_id,
        "datos_usuario": payload.model_dump(mode="json"),
    }


@router.post(
    "/admin",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def create_admin(
    payload: AdminCreate,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("GESTIONAR_USUARIOS"),
) -> dict[str, Any]:
    del principal
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT 1
        FROM Usuario
        WHERE nombre_usuario = %s OR email = %s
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
        INSERT INTO Usuario (nombre_usuario, email, password_hash)
        VALUES (%s, %s, %s)
        RETURNING idUsuario
        """,
        (payload.nombre_usuario, payload.email, hash_password(payload.password)),
    )
    row = cursor.fetchone()
    if row is None:
        raise RuntimeError("La base de datos no devolvió el ID del usuario")
    user_id = int(row[0])
    cursor.execute(
        """
        INSERT INTO UsuarioRol (idUsuario, idRol)
        SELECT %s, r.idRol
        FROM Rol r
        WHERE r.nombre = 'admin'
        ON CONFLICT (idUsuario, idRol) DO NOTHING
        """,
        (user_id,),
    )
    connection.commit()
    return {
        "idUsuario": user_id,
        "nombre_usuario": payload.nombre_usuario,
        "email": payload.email,
        "role": "admin",
        "permissions": ["GESTIONAR_USUARIOS", "GESTIONAR_MENU", "VER_PEDIDOS", "ACTUALIZAR_ESTADO"],
        "datos_usuario": None,
    }


@router.put("/super-admin/password", response_model=UserRead)
def update_superadmin_password(
    payload: SuperAdminPasswordUpdate,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("ACTUALIZAR"),
) -> dict[str, Any]:
    if principal.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo un administrador puede actualizar contraseñas",
        )

    cursor = connection.cursor()
    cursor.execute(
        """
        UPDATE Usuario
        SET password_hash = %s
        WHERE idUsuario = %s
        """,
        (hash_password(payload.password), principal.idUsuario),
    )
    connection.commit()
    return {
        "idUsuario": principal.idUsuario,
        "nombre_usuario": principal.nombre_usuario,
        "email": "superadmin@fuegoysombra.local",
        "role": "admin",
        "permissions": ["GESTIONAR_USUARIOS", "GESTIONAR_MENU", "VER_PEDIDOS", "ACTUALIZAR_ESTADO"],
        "datos_usuario": None,
    }
