"""Tests for application configuration and DATABASE_URL normalization."""

import pytest

from app.core.config import Settings


@pytest.mark.parametrize(
    ("raw_url", "expected_url"),
    [
        (
            "postgres://user:pass@db.example.com:5432/rural_db",
            "postgresql+psycopg://user:pass@db.example.com:5432/rural_db",
        ),
        (
            "postgresql://user:pass@db.example.com:5432/rural_db?sslmode=require",
            "postgresql+psycopg://user:pass@db.example.com:5432/rural_db?sslmode=require",
        ),
        (
            "  postgresql://user:pass@db.example.com:5432/rural_db  ",
            "postgresql+psycopg://user:pass@db.example.com:5432/rural_db",
        ),
        (
            "postgresql+psycopg://user:pass@db.example.com:5432/rural_db",
            "postgresql+psycopg://user:pass@db.example.com:5432/rural_db",
        ),
        (
            "postgresql+psycopg2://user:pass@db.example.com:5432/rural_db",
            "postgresql+psycopg2://user:pass@db.example.com:5432/rural_db",
        ),
        (
            "sqlite:///./test.db",
            "sqlite:///./test.db",
        ),
    ],
)
def test_sqlalchemy_database_url_normalization(raw_url: str, expected_url: str) -> None:
    """Verify bare postgres/postgresql URLs normalize to psycopg while driver URLs stay intact."""
    settings = Settings(database_url=raw_url)
    assert settings.sqlalchemy_database_url == expected_url


def test_sqlalchemy_database_url_built_from_postgres_fields() -> None:
    """Verify URL is constructed from POSTGRES_* fields when DATABASE_URL is unset."""
    settings = Settings(
        database_url=None,
        postgres_user="appuser",
        postgres_password="p@ssword",
        postgres_host="db",
        postgres_port=5432,
        postgres_db="rural_education_db",
    )
    assert (
        settings.sqlalchemy_database_url
        == "postgresql+psycopg://appuser:p%40ssword@db:5432/rural_education_db"
    )
