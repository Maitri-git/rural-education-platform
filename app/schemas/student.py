"""Pydantic schemas for students."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StudentCreate(BaseModel):
    """Student information provided during drive registration."""

    full_name: str = Field(..., min_length=1, max_length=200)
    age: int = Field(..., gt=0, le=120)
    guardian_contact: str | None = Field(default=None, min_length=3, max_length=100)

    @field_validator("full_name", mode="before")
    @classmethod
    def strip_full_name(cls, value: object) -> object:
        """Trim whitespace from full_name."""
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("guardian_contact", mode="before")
    @classmethod
    def normalize_guardian_contact(cls, value: object) -> object:
        """Trim guardian_contact and normalize blank strings to None."""
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value


class StudentResponse(BaseModel):
    """Response payload representing a student."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    age: int
    guardian_contact: str | None
    created_at: datetime
