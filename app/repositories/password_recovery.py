import psycopg


class PasswordRecoveryRepository:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def get_user_id_by_email(self, email: str) -> int | None:
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT idUsuario FROM Usuario WHERE email = %s",
            (email,),
        )
        row = cursor.fetchone()
        return int(row[0]) if row is not None else None

    def invalidate_active_tokens(self, user_id: int) -> None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            UPDATE PasswordResetToken
            SET used_at = COALESCE(used_at, CURRENT_TIMESTAMP)
            WHERE idUsuario = %s AND used_at IS NULL
              AND expires_at > CURRENT_TIMESTAMP
            """,
            (user_id,),
        )

    def create_token(
        self, user_id: int, token_hash: str, expires_in_minutes: int
    ) -> None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO PasswordResetToken (idUsuario, token_hash, expires_at)
            VALUES (%s, %s, CURRENT_TIMESTAMP + (%s * INTERVAL '1 minute'))
            """,
            (user_id, token_hash, expires_in_minutes),
        )

    def get_valid_token(self, token_hash: str) -> tuple[int, int] | None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT idPasswordResetToken, idUsuario
            FROM PasswordResetToken
            WHERE token_hash = %s
              AND used_at IS NULL
              AND expires_at > CURRENT_TIMESTAMP
            """,
            (token_hash,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return int(row[0]), int(row[1])

    def mark_token_used(self, token_id: int) -> None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            UPDATE PasswordResetToken
            SET used_at = CURRENT_TIMESTAMP
            WHERE idPasswordResetToken = %s
            """,
            (token_id,),
        )

    def mark_all_unused_tokens_used(self, user_id: int) -> None:
        cursor = self.connection.cursor()
        cursor.execute(
            """
            UPDATE PasswordResetToken
            SET used_at = CURRENT_TIMESTAMP
            WHERE idUsuario = %s AND used_at IS NULL
            """,
            (user_id,),
        )
