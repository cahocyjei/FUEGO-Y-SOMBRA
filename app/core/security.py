from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

import jwt
from fastapi import HTTPException, status
from fastapi.security import HTTPBearer

from app.core.config import settings


bearer_scheme = HTTPBearer(auto_error=False)


class AuthenticatedUser:
    def __init__(self, idUsuario: int, nombre_usuario: str = "", role: str = "customer", permissions: tuple[str, ...] = ()):
        self.idUsuario = idUsuario
        self.nombre_usuario = nombre_usuario
        self.role = role
        self.permissions = permissions


def _encode_token(*, subject: int, role: str, token_type: str, expires_delta: timedelta) -> tuple[str, datetime]:
    now = datetime.now(timezone.utc)
    expires = now + expires_delta
    claims: dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "type": token_type,
        "iat": now,
        "exp": expires,
        "jti": str(uuid4()),
    }
    if settings.jwt_issuer:
        claims["iss"] = settings.jwt_issuer
    if settings.jwt_audience:
        claims["aud"] = settings.jwt_audience
    return jwt.encode(claims, settings.jwt_secret, algorithm=settings.jwt_algorithm), expires


def create_access_token(subject: int, role: str) -> tuple[str, datetime]:
    return _encode_token(subject=subject, role=role, token_type="access", expires_delta=timedelta(minutes=settings.access_token_minutes))


def create_refresh_token(subject: int, role: str) -> tuple[str, datetime]:
    return _encode_token(subject=subject, role=role, token_type="refresh", expires_delta=timedelta(days=settings.refresh_token_days))


def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
        )
    except jwt.PyJWTError as error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token invalido o expirado", headers={"WWW-Authenticate": "Bearer"}) from error
    if claims.get("type") != expected_type:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Tipo de token invalido", headers={"WWW-Authenticate": "Bearer"})
    return claims
