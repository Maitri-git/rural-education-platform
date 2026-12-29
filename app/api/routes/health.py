"""Health check endpoints."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import check_database_connection, get_db
from app.schemas.health import HealthResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Health"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get(
    "/health",
    response_model=HealthResponse,
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": HealthResponse,
            "description": "Database is unreachable",
        }
    },
    summary="Application health check",
)
def health_check(db: DbSession, response: Response) -> HealthResponse:
    """Verify application and database connectivity status."""
    settings = get_settings()
    if not check_database_connection(db):
        logger.warning("Health check failed: database is unreachable")
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(
            status="unhealthy",
            service=settings.app_name,
            environment=settings.app_env,
            checks={"database": "error"},
        )

    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
        checks={"database": "ok"},
    )
