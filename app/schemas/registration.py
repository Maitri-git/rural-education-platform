"""Pydantic schemas for student drive registrations."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.student import StudentCreate, StudentResponse


class RegistrationCreate(StudentCreate):
    """Request payload to register a student for an education drive."""


class RegistrationResponse(BaseModel):
    """Response payload representing a student's drive registration."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    drive_id: int
    student_id: int
    idempotency_key: str
    request_hash: str
    created_at: datetime
    student: StudentResponse
