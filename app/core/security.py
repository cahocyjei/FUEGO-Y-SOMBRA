from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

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


def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)) -> AuthenticatedUser:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Se requiere un token Bearer", headers={"WWW-Authenticate": "Bearer"})
    claims = decode_token(credentials.credentials, "access")
    try:
        user_id = int(claims["sub"])
        role = str(claims["role"])
    except (KeyError, TypeError, ValueError) as error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token sin claims requeridos", headers={"WWW-Authenticate": "Bearer"}) from error
    if role not in {"customer", "staff", "delivery", "admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Rol invalido")
    return AuthenticatedUser(idUsuario=user_id, nombre_usuario="", role=role)


def require_roles(*allowed_roles: str):
    def dependency(principal: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
        if principal.role not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes permisos para realizar esta accion")
        return principal

    return Depends(dependency)
