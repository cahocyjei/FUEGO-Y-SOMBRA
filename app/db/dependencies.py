from collections.abc import Iterator
from dataclasses import dataclass
from typing import Callable

import pyodbc
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.db.connection import get_connection
from app.services.passwords import verify_password


def get_db() -> Iterator[pyodbc.Connection]:
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.close()


@dataclass(frozen=True)
class AuthenticatedUser:
    idUsuario: int
    nombre_usuario: str
    role: str
    permissions: tuple[str, ...]


security = HTTPBasic(auto_error=False)


def authenticate(
    credentials: HTTPBasicCredentials | None = Depends(security),
    connection: pyodbc.Connection = Depends(get_db),
) -> AuthenticatedUser:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Se requieren credenciales HTTP Basic",
            headers={"WWW-Authenticate": "Basic"},
        )

    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT u.idUsuario, u.nombre_usuario, u.password_hash,
               r.nombre, p.nombre
        FROM dbo.Usuario u
        LEFT JOIN dbo.UsuarioRol ur ON ur.idUsuario = u.idUsuario
        LEFT JOIN dbo.Rol r ON r.idRol = ur.idRol
        LEFT JOIN dbo.RolPermiso rp ON rp.idRol = r.idRol
        LEFT JOIN dbo.Permiso p ON p.idPermiso = rp.idPermiso
        WHERE u.nombre_usuario = ?
        """,
        (credentials.username,),
    )
    rows = cursor.fetchall()
    if not rows or not verify_password(credentials.password, rows[0][2]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Nombre de usuario o contraseña incorrectos",
            headers={"WWW-Authenticate": "Basic"},
        )

    first = rows[0]
    role = str(first[3]) if first[3] is not None else "USER"
    permissions = tuple(
        sorted({str(row[4]) for row in rows if row[4] is not None})
    )
    return AuthenticatedUser(
        idUsuario=int(first[0]),
        nombre_usuario=str(first[1]),
        role=role,
        permissions=permissions,
    )


def require_permission(permission: str) -> Callable:
    def dependency(
        principal: AuthenticatedUser = Depends(authenticate),
    ) -> AuthenticatedUser:
        if (
            permission not in principal.permissions
            and principal.role != "SUPER-ADMIN"
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"No tienes permiso para realizar la accion: {permission}",
            )
        return principal

    return Depends(dependency)
