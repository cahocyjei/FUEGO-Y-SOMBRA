from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    api_title: str = "Fuego y Sombra API"
    api_version: str = "1.0.0"
    api_v1_prefix: str = "/api/v1"
    super_admin_username: str = "FStroyka"
    super_admin_initial_password: str  = "W1914FSjjj"
    jwt_secret: str = "w1914fuegosombra"
    jwt_algorithm: str = "HS256"
    jwt_issuer: str | None = None
    jwt_audience: str | None = None
    access_token_minutes: int = 15
    refresh_token_days: int = 30
    password_reset_token_minutes: int = 30
    password_reset_return_token: bool = False
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None
    smtp_use_tls: bool = True


settings = Settings()

API_TITLE = settings.api_title
API_VERSION = settings.api_version
API_V1_PREFIX = settings.api_v1_prefix.rstrip("/")
SUPER_ADMIN_USERNAME = settings.super_admin_username
SUPER_ADMIN_INITIAL_PASSWORD = settings.super_admin_initial_password
