from dataclasses import dataclass

import pyodbc


@dataclass(frozen=True)
class RoleAssignment:
    idUsuario: int
    nombre_usuario: str
    role: str


class RoleRepository:
    def __init__(self, connection: pyodbc.Connection):
        self.connection = connection

    def assign_role(self, user_id: int, role_name: str) -> None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO dbo.UsuarioRol (idUsuario, idRol)
            SELECT ?, r.idRol
            FROM dbo.Rol r
            WHERE r.nombre = ?
            """,
            (user_id, role_name),
        )
        self.connection.commit()

    def get_role(self, user_id: int) -> str:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT r.nombre
            FROM dbo.UsuarioRol ur
            JOIN dbo.Rol r ON r.idRol = ur.idRol
            WHERE ur.idUsuario = ?
            """,
            (user_id,),
        )
        row = cursor.fetchone()
        return str(row[0]) if row is not None else "customer"
