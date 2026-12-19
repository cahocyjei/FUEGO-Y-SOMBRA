from hashlib import sha256
from secrets import token_urlsafe
from smtplib import SMTP, SMTPException
from typing import Any

import pyodbc
from fastapi import APIRouter, Depends

from app.core.config import settings
from app.db.dependencies import get_db
from app.schemas.resources import PasswordRecoveryRequest, PasswordResetRequest
from app.services.passwords import hash_password


router = APIRouter(prefix="/usuarios", tags=["Recuperacion de contraseña"])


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


@router.post("/recuperar-password")
@router.post("/password-recovery/request")
def request_password_recovery(
    payload: PasswordRecoveryRequest,
    connection: pyodbc.Connection = Depends(get_db),
) -> dict[str, Any]:
    cursor = connection.cursor()
    cursor.execute(
        "SELECT idUsuario FROM dbo.Usuario WHERE email = ?",
        (payload.email,),
    )
    row = cursor.fetchone()

    response: dict[str, Any] = {
        "message": "Si el correo existe, recibirás instrucciones para restablecer la contraseña"
    }
    if row is None:
        return response

    user_id = int(row[0])
    cursor.execute(
        """
        UPDATE dbo.PasswordResetToken
        SET used_at = COALESCE(used_at, SYSUTCDATETIME())
        WHERE idUsuario = ? AND used_at IS NULL
          AND expires_at > SYSUTCDATETIME()
        """,
        (user_id,),
    )

    reset_token = token_urlsafe(32)
    token_hash = sha256(reset_token.encode()).hexdigest()
    cursor.execute(
        """
        INSERT INTO dbo.PasswordResetToken (idUsuario, token_hash, expires_at)
        VALUES (?, ?, DATEADD(MINUTE, ?, SYSUTCDATETIME()))
        """,
        (user_id, token_hash, settings.password_reset_token_minutes),
    )
    connection.commit()

    _send_reset_email(payload.email, reset_token)
    if settings.password_reset_return_token:
        response["reset_token"] = reset_token
    return response


@router.post("/restablecer-password")
@router.post("/password-recovery/confirm")
def reset_password(
    payload: PasswordResetRequest,
    connection: pyodbc.Connection = Depends(get_db),
) -> dict[str, str]:
    token_hash = sha256(payload.token.encode()).hexdigest()
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT idPasswordResetToken, idUsuario
        FROM dbo.PasswordResetToken
        WHERE token_hash = ?
          AND used_at IS NULL
          AND expires_at > SYSUTCDATETIME()
        """,
        (token_hash,),
    )
    row = cursor.fetchone()
    if row is None:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El token es invalido o ha expirado",
        )

    reset_id = int(row[0])
    user_id = int(row[1])
    cursor.execute(
        "UPDATE dbo.Usuario SET password_hash = ? WHERE idUsuario = ?",
        (hash_password(payload.new_password), user_id),
    )
    cursor.execute(
        "UPDATE dbo.PasswordResetToken SET used_at = SYSUTCDATETIME() WHERE idPasswordResetToken = ?",
        (reset_id,),
    )
    cursor.execute(
        "UPDATE dbo.PasswordResetToken SET used_at = SYSUTCDATETIME() WHERE idUsuario = ? AND used_at IS NULL",
        (user_id,),
    )
    cursor.execute(
        "UPDATE dbo.RefreshToken SET revoked_at = SYSUTCDATETIME() WHERE idUsuario = ? AND revoked_at IS NULL",
        (user_id,),
    )
    connection.commit()
    return {"message": "Contraseña restablecida correctamente"}
