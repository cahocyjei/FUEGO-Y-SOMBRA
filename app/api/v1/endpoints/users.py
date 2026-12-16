from typing import Any

import pyodbc
from fastapi import APIRouter, Depends, HTTPException, status

from app.db.dependencies import get_db
from app.schemas.resources import UserCreate, UserLogin, UserRead
from app.services.passwords import hash_password, verify_password


router = APIRouter(prefix="/usuarios", tags=["Usuarios"])


def _serialize_user(row: Any) -> dict[str, Any]:
    user: dict[str, Any] = {
        "idUsuario": row[0],
        "nombre_usuario": row[1],
        "email": row[2],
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
            d.direccion, d.pais, d.ciudad, d.departamento
        FROM dbo.Usuario AS u
        LEFT JOIN dbo.DatosUsuario AS d ON d.idUsuario = u.idUsuario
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
    return _serialize_user(row)
