from datetime import date
from typing import Literal

from pydantic import Field

from app.schemas.base import APIModel


class DatosUsuario(APIModel):
    nombre: str = Field(min_length=1, max_length=150)
    documento: str = Field(min_length=1, max_length=50)
    telefono: str = Field(min_length=1, max_length=30)
    fecha_nacimiento: date
    direccion: str = Field(min_length=1, max_length=250)
    pais: str = Field(min_length=1, max_length=100)
    ciudad: str = Field(min_length=1, max_length=100)
    departamento: str = Field(min_length=1, max_length=100)


class UserCreate(APIModel):
    nombre_usuario: str = Field(min_length=3, max_length=50)
    email: str = Field(
        min_length=6,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )
    password: str = Field(min_length=8, max_length=128)
    datos_usuario: DatosUsuario | None = None


class UserLogin(APIModel):
    nombre_usuario: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)


class UserRead(APIModel):
    idUsuario: int
    nombre_usuario: str
    email: str
    role: Literal["customer", "staff", "delivery", "admin"] = "customer"
    permissions: list[str] = Field(default_factory=list)
    datos_usuario: DatosUsuario | None = None
    access_token: str | None = None
    refresh_token: str | None = None


class AdminCreate(APIModel):
    nombre_usuario: str = Field(min_length=3, max_length=50)
    email: str = Field(
        min_length=6,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )
    password: str = Field(min_length=8, max_length=128)


class SuperAdminPasswordUpdate(APIModel):
    password: str = Field(min_length=8, max_length=128)


class RefreshTokenRequest(APIModel):
    refresh_token: str = Field(min_length=20)


class UserRoleUpdate(APIModel):
    role: Literal["customer", "staff", "delivery", "admin"]
