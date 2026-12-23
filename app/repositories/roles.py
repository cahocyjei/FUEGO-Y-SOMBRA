from dataclasses import dataclass

import psycopg


@dataclass(frozen=True)
class RoleAssignment:
    idUsuario: int
    nombre_usuario: str
    role: str


class RoleRepository:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def assign_role(self, user_id: int, role_name: str) -> None:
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
        self.connection.commit()

    def get_role(self, user_id: int) -> str:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT r.nombre
            FROM UsuarioRol ur
            JOIN Rol r ON r.idRol = ur.idRol
            WHERE ur.idUsuario = %s
            """,
            (user_id,),
        )
        row = cursor.fetchone()
        return str(row[0]) if row is not None else "customer"
