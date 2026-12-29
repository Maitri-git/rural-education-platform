"""Tests for application health check endpoint and database connectivity helper."""

from collections.abc import Generator
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app.core import database
from app.core.database import check_database_connection, get_db
from app.main import app


def test_health_check_returns_ok_when_database_is_reachable(client: TestClient) -> None:
    """Verify /health returns 200 and status ok when database connectivity succeeds."""
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"]
    assert payload["environment"]
    assert payload["checks"] == {"database": "ok"}


def test_health_check_returns_503_when_database_is_unreachable(client: TestClient) -> None:
    """Verify /health returns 503 unhealthy without leaking credentials on DB errors."""
    failing_session = MagicMock()
    failing_session.execute.side_effect = OperationalError(
        "SELECT 1",
        {},
        Exception("connection to postgresql://postgres:secret_password@localhost:5432 failed"),
    )

    def override_failing_db() -> Generator[MagicMock, None, None]:
        yield failing_session

    app.dependency_overrides[get_db] = override_failing_db
    try:
        response = client.get("/health")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "unhealthy"
    assert payload["service"]
    assert payload["environment"]
    assert payload["checks"] == {"database": "error"}
    assert "secret_password" not in response.text
    assert "postgresql://" not in response.text


def test_check_database_connection_direct_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify check_database_connection() handles healthy and failing engine connections."""
    healthy_conn = MagicMock()
    healthy_cm = MagicMock()
    healthy_cm.__enter__.return_value = healthy_conn
    healthy_cm.__exit__.return_value = False
    monkeypatch.setattr(database.engine, "connect", lambda: healthy_cm)

    assert check_database_connection() is True
    healthy_conn.execute.assert_called_once()

    def raise_db_error() -> MagicMock:
        raise SQLAlchemyError("database unavailable")

    monkeypatch.setattr(database.engine, "connect", raise_db_error)
    assert check_database_connection() is False
