from collections.abc import Mapping
from typing import Any

import psycopg


class UserRepository:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def exists_by_username_or_email(self, username: str, email: str) -> bool:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT 1
            FROM Usuario
            WHERE nombre_usuario = %s OR email = %s
            """,
            (username, email),
        )
        return cursor.fetchone() is not None

    def create_user(self, username: str, email: str, password_hash: str) -> int:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO Usuario (nombre_usuario, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING idUsuario
            """,
            (username, email, password_hash),
        )
        row = cursor.fetchone()
        if row is None:
            raise RuntimeError("The database did not return the created user ID")
        return int(row[0])

    def get_for_login(self, username: str) -> dict[str, Any] | None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT
                u.idUsuario AS "idUsuario",
                u.nombre_usuario AS nombre_usuario,
                u.email AS email,
                u.password_hash AS password_hash,
                d.nombre AS nombre,
                d.documento AS documento,
                d.telefono AS telefono,
                d.fecha_nacimiento AS fecha_nacimiento,
                d.direccion AS direccion,
                d.pais AS pais,
                d.ciudad AS ciudad,
                d.departamento AS departamento
            FROM Usuario AS u
            LEFT JOIN DatosUsuario AS d ON d.idUsuario = u.idUsuario
            WHERE u.nombre_usuario = %s
            """,
            (username,),
        )
        row = cursor.fetchone()
        return self._row_to_dict(cursor, row) if row is not None else None

    def get_summary(self, user_id: int) -> dict[str, Any] | None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT
                idUsuario AS "idUsuario",
                nombre_usuario AS nombre_usuario,
                email AS email
            FROM Usuario
            WHERE idUsuario = %s
            """,
            (user_id,),
        )
        row = cursor.fetchone()
        return self._row_to_dict(cursor, row) if row is not None else None

    def insert_refresh_token(
        self, user_id: int, token_hash: str, expires_at: Any
    ) -> None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO RefreshToken (idUsuario, token_hash, expires_at)
            VALUES (%s, %s, %s)
            """,
            (user_id, token_hash, expires_at),
        )

    def get_refresh_token(self, token_hash: str) -> dict[str, Any] | None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT
                idUsuario AS "idUsuario",
                expires_at AS expires_at,
                revoked_at AS revoked_at
            FROM RefreshToken
            WHERE token_hash = %s
              AND expires_at > CURRENT_TIMESTAMP
            """,
            (token_hash,),
        )
        row = cursor.fetchone()
        return self._row_to_dict(cursor, row) if row is not None else None

    def revoke_refresh_token(self, token_hash: str) -> None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            UPDATE RefreshToken
            SET revoked_at = CURRENT_TIMESTAMP
            WHERE token_hash = %s AND revoked_at IS NULL
            """,
            (token_hash,),
        )

    def upsert_profile(self, user_id: int, profile: Mapping[str, Any]) -> None:
        cursor = self.connection.cursor()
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
                profile["nombre"],
                profile["documento"],
                profile["telefono"],
                profile["fecha_nacimiento"],
                profile["direccion"],
                profile["pais"],
                profile["ciudad"],
                profile["departamento"],
            ),
        )

    def update_password(self, user_id: int, password_hash: str) -> bool:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            UPDATE Usuario
            SET password_hash = %s
            WHERE idUsuario = %s
            """,
            (password_hash, user_id),
        )
        return cursor.rowcount > 0

    def revoke_all_refresh_tokens(self, user_id: int) -> None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            UPDATE RefreshToken
            SET revoked_at = CURRENT_TIMESTAMP
            WHERE idUsuario = %s AND revoked_at IS NULL
            """,
            (user_id,),
        )

    @staticmethod
    def _row_to_dict(
        cursor: psycopg.Cursor[Any], row: tuple[Any, ...]
    ) -> dict[str, Any]:
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))
