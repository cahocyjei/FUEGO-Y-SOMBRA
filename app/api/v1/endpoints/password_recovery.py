from typing import Any

import psycopg
from fastapi import APIRouter, Depends

from app.db.dependencies import get_db
from app.schemas.resources import PasswordRecoveryRequest, PasswordResetRequest
from app.services.password_recovery import PasswordRecoveryService


router = APIRouter(prefix="/usuarios", tags=["Recuperacion de contraseña"])


@router.post("/recuperar-password")
@router.post("/password-recovery/request")
def request_password_recovery(
    payload: PasswordRecoveryRequest,
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, Any]:
    return PasswordRecoveryService(connection).request(payload.email)


@router.post("/restablecer-password")
@router.post("/password-recovery/confirm")
def reset_password(
    payload: PasswordResetRequest,
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, str]:
    return PasswordRecoveryService(connection).reset(
        payload.token,
        payload.new_password,
    )
