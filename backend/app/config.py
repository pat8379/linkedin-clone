import logging
import os
import secrets
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DATABASE_URL = "postgresql+psycopg://cove:cove@localhost:54329/cove"


def normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    scheme, sep, rest = url.partition("://")
    if sep and scheme == "postgresql":
        return "postgresql+psycopg://" + rest
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    app_env: str = "development"
    database_url: str = DEFAULT_DATABASE_URL
    jwt_secret: str = ""

    @field_validator("database_url")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        return normalize_database_url(value)


@lru_cache
def get_settings() -> Settings:
    if not os.environ.get("DATABASE_URL") and os.environ.get("VERCEL"):
        raise RuntimeError("DATABASE_URL is required")
    settings = Settings()
    if not settings.jwt_secret:
        if settings.app_env != "development" or os.environ.get("VERCEL"):
            raise RuntimeError("JWT_SECRET is required outside local development")
        settings.jwt_secret = secrets.token_urlsafe(32)
        logging.getLogger("cove").warning(
            "JWT_SECRET is not set; using an ephemeral development key"
        )
    return settings
