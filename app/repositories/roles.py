from dataclasses import dataclass

import psycopg


@dataclass(frozen=True)
class UserAccess:
    idUsuario: int
    nombre_usuario: str
    role: str
    permissions: tuple[str, ...]


class RoleRepository:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def assign_role(self, user_id: int, role_name: str) -> bool:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO UsuarioRol (idUsuario, idRol)
            SELECT %s, r.idRol
            FROM Rol r
            WHERE r.nombre = %s
            ON CONFLICT (idUsuario, idRol) DO NOTHING
            """,
            (user_id, role_name),
        )
        return cursor.rowcount > 0

    def clear_roles(self, user_id: int) -> None:
        cursor = self.connection.cursor()
        cursor.execute(
            "DELETE FROM UsuarioRol WHERE idUsuario = %s",
            (user_id,),
        )

    def get_user_access(self, user_id: int) -> UserAccess | None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT
                u.idUsuario,
                u.nombre_usuario,
                COALESCE(
                    array_agg(DISTINCT r.nombre)
                        FILTER (WHERE r.nombre IS NOT NULL),
                    ARRAY[]::VARCHAR[]
                ) AS roles,
                COALESCE(
                    array_agg(DISTINCT p.nombre)
                        FILTER (WHERE p.nombre IS NOT NULL),
                    ARRAY[]::VARCHAR[]
                ) AS permissions
            FROM Usuario AS u
            LEFT JOIN UsuarioRol AS ur ON ur.idUsuario = u.idUsuario
            LEFT JOIN Rol AS r ON r.idRol = ur.idRol
            LEFT JOIN RolPermiso AS rp ON rp.idRol = r.idRol
            LEFT JOIN Permiso AS p ON p.idPermiso = rp.idPermiso
            WHERE u.idUsuario = %s
            GROUP BY u.idUsuario, u.nombre_usuario
            """,
            (user_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        roles = tuple(row[2] or ())
        if len(roles) != 1:
            raise ValueError("A user must have exactly one assigned role")

        role = str(roles[0]).strip().casefold()
        role = {
            "super-admin": "admin",
            "user": "customer",
        }.get(role, role)
        if role not in {"customer", "staff", "delivery", "admin"}:
            raise ValueError("The user's assigned role is not supported")

        return UserAccess(
            idUsuario=int(row[0]),
            nombre_usuario=str(row[1]),
            role=role,
            permissions=tuple(sorted(str(permission) for permission in (row[3] or ()))),
        )
