from hashlib import sha256
from typing import Any

import psycopg

from app.core.security import (
    AuthenticatedUser,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.repositories.roles import RoleRepository, UserAccess
from app.repositories.users import UserRepository
from app.schemas.resources import (
    AdminCreate,
    DatosUsuario,
    SuperAdminPasswordUpdate,
    UserCreate,
    UserLogin,
    UserRoleUpdate,
)
from app.services.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)
from app.services.passwords import hash_password, verify_password


class UserService:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection
        self.repository = UserRepository(connection)
        self.roles = RoleRepository(connection)

    def register(self, payload: UserCreate) -> dict[str, Any]:
        if self.repository.exists_by_username_or_email(
            payload.nombre_usuario, payload.email
        ):
            raise ConflictError("El nombre de usuario o el correo ya está registrado")

        try:
            user_id = self.repository.create_user(
                payload.nombre_usuario,
                payload.email,
                hash_password(payload.password),
            )
            if not self.roles.assign_role(user_id, "customer"):
                raise RuntimeError("The new user could not be assigned the customer role")
            access = self.roles.get_user_access(user_id)
            if access is None or not access.permissions:
                raise RuntimeError(
                    "The new user was not assigned a role with permissions"
                )
            if payload.datos_usuario is not None:
                self.repository.upsert_profile(
                    user_id,
                    payload.datos_usuario.model_dump(),
                )
            self.connection.commit()
        except psycopg.IntegrityError as error:
            self.connection.rollback()
            raise ConflictError(
                "El nombre de usuario o el correo ya está registrado"
            ) from error

        return {
            "idUsuario": user_id,
            "nombre_usuario": payload.nombre_usuario,
            "email": payload.email,
            "role": access.role,
            "permissions": list(access.permissions),
            "datos_usuario": (
                payload.datos_usuario.model_dump()
                if payload.datos_usuario is not None
                else None
            ),
        }

    def login(self, payload: UserLogin) -> dict[str, Any]:
        record = self.repository.get_for_login(payload.nombre_usuario)
        if record is None or not verify_password(
            payload.password, record["password_hash"]
        ):
            raise UnauthorizedError("Nombre de usuario o contraseña incorrectos")

        try:
            access = self.roles.get_user_access(int(record["idUsuario"]))
        except ValueError as error:
            raise ForbiddenError(
                "La cuenta no tiene una asignación de rol válida"
            ) from error
        if access is None:
            raise ForbiddenError("La cuenta no tiene un rol asignado")

        user = self._serialize_user(record, access)
        access_token, _ = create_access_token(access.idUsuario, access.role)
        refresh_token, refresh_expires = create_refresh_token(
            access.idUsuario, access.role
        )
        self.repository.insert_refresh_token(
            access.idUsuario,
            sha256(refresh_token.encode()).hexdigest(),
            refresh_expires,
        )
        self.connection.commit()
        user["access_token"] = access_token
        user["refresh_token"] = refresh_token
        return user

    def refresh(self, refresh_token: str) -> dict[str, str]:
        claims = decode_token(refresh_token, "refresh")
        try:
            user_id = int(claims["sub"])
        except (KeyError, TypeError, ValueError) as error:
            raise UnauthorizedError("Refresh token invalido") from error

        token_hash = sha256(refresh_token.encode()).hexdigest()
        record = self.repository.get_refresh_token(token_hash)
        if (
            record is None
            or record["revoked_at"] is not None
            or int(record["idUsuario"]) != user_id
        ):
            raise UnauthorizedError("Refresh token revocado o invalido")

        try:
            access = self.roles.get_user_access(user_id)
        except ValueError as error:
            raise ForbiddenError(
                "La cuenta no tiene una asignación de rol válida"
            ) from error
        if access is None:
            raise UnauthorizedError("El usuario del token ya no existe")

        self.repository.revoke_refresh_token(token_hash)
        access_token, _ = create_access_token(user_id, access.role)
        new_refresh_token, refresh_expires = create_refresh_token(
            user_id, access.role
        )
        self.repository.insert_refresh_token(
            user_id,
            sha256(new_refresh_token.encode()).hexdigest(),
            refresh_expires,
        )
        self.connection.commit()
        return {
            "access_token": access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
        }

    def update_role(
        self, user_id: int, payload: UserRoleUpdate
    ) -> dict[str, Any]:
        user = self.repository.get_summary(user_id)
        if user is None:
            raise NotFoundError("Usuario no encontrado")

        self.roles.clear_roles(user_id)
        if not self.roles.assign_role(user_id, payload.role):
            raise RuntimeError("The requested user role could not be assigned")
        try:
            access = self.roles.get_user_access(user_id)
        except ValueError as error:
            raise ForbiddenError(
                "La cuenta no tiene una asignación de rol válida"
            ) from error
        if access is None or not access.permissions:
            raise RuntimeError("The updated user role has no configured permissions")
        self.connection.commit()
        return {
            **user,
            "role": access.role,
            "permissions": list(access.permissions),
            "datos_usuario": None,
        }

    def update_profile(
        self,
        user_id: int,
        payload: DatosUsuario,
        principal: AuthenticatedUser,
    ) -> dict[str, Any]:
        if principal.role != "admin" and principal.idUsuario != user_id:
            raise ForbiddenError(
                "No tienes permisos para actualizar los datos de este usuario"
            )
        if self.repository.get_summary(user_id) is None:
            raise NotFoundError("Usuario no encontrado")
        self.repository.upsert_profile(
            user_id,
            payload.model_dump(),
        )
        self.connection.commit()
        return {
            "idUsuario": user_id,
            "datos_usuario": payload.model_dump(mode="json"),
        }

    def create_admin(self, payload: AdminCreate) -> dict[str, Any]:
        if self.repository.exists_by_username_or_email(
            payload.nombre_usuario, payload.email
        ):
            raise ConflictError("El nombre de usuario o el correo ya está registrado")

        try:
            user_id = self.repository.create_user(
                payload.nombre_usuario,
                payload.email,
                hash_password(payload.password),
            )
            if not self.roles.assign_role(user_id, "admin"):
                raise RuntimeError("The new administrator could not be assigned")
            access = self.roles.get_user_access(user_id)
            if access is None or not access.permissions:
                raise RuntimeError(
                    "The new administrator was not assigned a role with permissions"
                )
            self.connection.commit()
        except psycopg.IntegrityError as error:
            self.connection.rollback()
            raise ConflictError(
                "El nombre de usuario o el correo ya está registrado"
            ) from error

        return {
            "idUsuario": user_id,
            "nombre_usuario": payload.nombre_usuario,
            "email": payload.email,
            "role": access.role,
            "permissions": list(access.permissions),
            "datos_usuario": None,
        }

    def update_admin_password(
        self,
        payload: SuperAdminPasswordUpdate,
        principal: AuthenticatedUser,
    ) -> dict[str, Any]:
        if principal.role != "admin":
            raise ForbiddenError("Solo un administrador puede actualizar contraseñas")
        if not self.repository.update_password(
            principal.idUsuario,
            hash_password(payload.password),
        ):
            raise NotFoundError("Usuario no encontrado")
        self.connection.commit()
        return {
            "idUsuario": principal.idUsuario,
            "nombre_usuario": principal.nombre_usuario,
            "email": "superadmin@fuegoysombra.local",
            "role": principal.role,
            "permissions": list(principal.permissions),
            "datos_usuario": None,
        }

    @staticmethod
    def _serialize_user(
        record: dict[str, Any], access: UserAccess
    ) -> dict[str, Any]:
        user: dict[str, Any] = {
            "idUsuario": record["idUsuario"],
            "nombre_usuario": record["nombre_usuario"],
            "email": record["email"],
            "role": access.role,
            "permissions": list(access.permissions),
            "datos_usuario": None,
        }
        if record["nombre"] is not None:
            user["datos_usuario"] = {
                "nombre": record["nombre"],
                "documento": record["documento"],
                "telefono": record["telefono"],
                "fecha_nacimiento": record["fecha_nacimiento"],
                "direccion": record["direccion"],
                "pais": record["pais"],
                "ciudad": record["ciudad"],
                "departamento": record["departamento"],
            }
        return user
