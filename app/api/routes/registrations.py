"""Student registration API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.registration import RegistrationCreate, RegistrationResponse
from app.services.exceptions import (
    DriveCapacityExceededError,
    DriveNotFoundError,
    DriveUnavailableError,
    DuplicateRegistrationError,
    IdempotencyConflictError,
)
from app.services.registration_service import RegistrationService

router = APIRouter(prefix="/drives/{drive_id}/registrations", tags=["Registrations"])

DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "",
    response_model=RegistrationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a student for an education drive",
)
def register_student(
    drive_id: int,
    payload: RegistrationCreate,
    idempotency_key: Annotated[
        str,
        Header(alias="Idempotency-Key", min_length=1, max_length=128),
    ],
    db: DbSession,
) -> RegistrationResponse:
    """Register a student for a drive using an Idempotency-Key header for safe retries."""
    if not idempotency_key.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Idempotency-Key header must not be blank.",
        )

    service = RegistrationService(db)
    try:
        registration = service.register_student(
            drive_id=drive_id,
            idempotency_key=idempotency_key,
            data=payload,
        )
    except DriveNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (
        IdempotencyConflictError,
        DuplicateRegistrationError,
        DriveCapacityExceededError,
        DriveUnavailableError,
    ) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    return RegistrationResponse.model_validate(registration)


@router.get(
    "",
    response_model=list[RegistrationResponse],
    summary="List registrations for an education drive",
)
def list_drive_registrations(
    drive_id: int,
    db: DbSession,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> list[RegistrationResponse]:
    """List all student registrations for a specific education drive."""
    service = RegistrationService(db)
    try:
        registrations = service.list_drive_registrations(
            drive_id=drive_id,
            skip=skip,
            limit=limit,
        )
    except DriveNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return [RegistrationResponse.model_validate(item) for item in registrations]
