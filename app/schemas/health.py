"""Health check response schema."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Response payload returned by the /health endpoint."""

    status: str = Field(..., examples=["ok"])
    service: str
    environment: str
    checks: dict[str, str] = Field(
        default_factory=dict,
        description="Component health check statuses (e.g. database: ok or error).",
    )
