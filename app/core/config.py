"""Application configuration loaded from environment variables."""

from functools import lru_cache
from urllib.parse import quote_plus

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings backed by environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Rural Education Drive Management API"
    app_env: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "rural_education_db"
    postgres_user: str = "postgres"
    postgres_password: str = ""
    database_url: str | None = None

    @staticmethod
    def _normalize_database_url(url: str) -> str:
        """Ensure bare postgres/postgresql URLs use the psycopg driver."""
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @computed_field
    @property
    def sqlalchemy_database_url(self) -> str:
        """Return the configured database URL or build one from POSTGRES_* variables."""
        if self.database_url:
            return self._normalize_database_url(self.database_url.strip())

        user = quote_plus(self.postgres_user)
        password = quote_plus(self.postgres_password)
        credentials = f"{user}:{password}" if password else user
        return (
            f"postgresql+psycopg://{credentials}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
