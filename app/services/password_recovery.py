from hashlib import sha256
from secrets import token_urlsafe
from smtplib import SMTP, SMTPException
from typing import Any

import psycopg

from app.core.config import settings
from app.repositories.password_recovery import PasswordRecoveryRepository
from app.repositories.users import UserRepository
from app.services.errors import BadRequestError
from app.services.passwords import hash_password


class PasswordRecoveryService:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection
        self.recovery_repository = PasswordRecoveryRepository(connection)
        self.user_repository = UserRepository(connection)

    def request(self, email: str) -> dict[str, Any]:
        response: dict[str, Any] = {
            "message": "Si el correo existe, recibirás instrucciones para restablecer la contraseña"
        }
        user_id = self.recovery_repository.get_user_id_by_email(email)
        if user_id is None:
            return response

        self.recovery_repository.invalidate_active_tokens(user_id)
        reset_token = token_urlsafe(32)
        self.recovery_repository.create_token(
            user_id,
            sha256(reset_token.encode()).hexdigest(),
            settings.password_reset_token_minutes,
        )
        self.connection.commit()

        self._send_reset_email(email, reset_token)
        if settings.password_reset_return_token:
            response["reset_token"] = reset_token
        return response

    def reset(self, token: str, new_password: str) -> dict[str, str]:
        token_hash = sha256(token.encode()).hexdigest()
        reset_record = self.recovery_repository.get_valid_token(token_hash)
        if reset_record is None:
            raise BadRequestError("El token es invalido o ha expirado")

        reset_id, user_id = reset_record
        if not self.user_repository.update_password(
            user_id, hash_password(new_password)
        ):
            raise RuntimeError("The password-reset user could not be updated")
        self.recovery_repository.mark_token_used(reset_id)
        self.recovery_repository.mark_all_unused_tokens_used(user_id)
        self.user_repository.revoke_all_refresh_tokens(user_id)
        self.connection.commit()
        return {"message": "Contraseña restablecida correctamente"}

    @staticmethod
    def _send_reset_email(email: str, reset_token: str) -> None:
        if not settings.smtp_host or not settings.smtp_from:
            return

        message = (
            "From: " + settings.smtp_from + "\r\n"
            "To: " + email + "\r\n"
            "Subject: Recuperacion de contraseña - Fuego y Sombra\r\n"
            "Content-Type: text/plain; charset=utf-8\r\n\r\n"
            "Usa este token para restablecer tu contraseña:\r\n\r\n"
            + reset_token
            + "\r\n\r\nEl token expira en "
            + str(settings.password_reset_token_minutes)
            + " minutos."
        )
        try:
            with SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
                if settings.smtp_use_tls:
                    smtp.starttls()
                if settings.smtp_username:
                    smtp.login(settings.smtp_username, settings.smtp_password or "")
                smtp.sendmail(settings.smtp_from, [email], message)
        except (SMTPException, TimeoutError, OSError):
            return
