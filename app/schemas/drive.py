"""Pydantic schemas for education drives."""

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class DriveStatus(StrEnum):
    """Allowed lifecycle statuses for an education drive."""

    PLANNED = "planned"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class EducationDriveCreate(BaseModel):
    """Request payload to create a new education drive."""

    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    location: str = Field(..., min_length=1, max_length=255)
    start_date: date
    end_date: date
    capacity: int = Field(..., gt=0, le=100000)
    status: DriveStatus = DriveStatus.PLANNED

    @field_validator("title", "location", mode="before")
    @classmethod
    def strip_required_text(cls, value: object) -> object:
        """Trim leading and trailing whitespace from required string fields."""
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("description", mode="before")
    @classmethod
    def normalize_optional_description(cls, value: object) -> object:
        """Normalize blank descriptions to None."""
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value

    @model_validator(mode="after")
    def validate_date_range(self) -> "EducationDriveCreate":
        """Ensure end_date is not earlier than start_date."""
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self


class EducationDriveResponse(BaseModel):
    """Response payload representing an education drive."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    location: str
    start_date: date
    end_date: date
    capacity: int
    status: str
    created_at: datetime
    updated_at: datetime
