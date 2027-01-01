from pydantic import Field

from app.schemas.base import APIModel


class PasswordRecoveryRequest(APIModel):
    email: str = Field(
        min_length=6,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )


class PasswordResetRequest(APIModel):
    token: str = Field(min_length=32, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)
