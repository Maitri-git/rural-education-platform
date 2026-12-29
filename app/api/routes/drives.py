"""Education drive API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.drive import EducationDriveCreate, EducationDriveResponse
from app.services.drive_service import DriveService
from app.services.exceptions import DriveNotFoundError

router = APIRouter(prefix="/drives", tags=["Education Drives"])

DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "",
    response_model=EducationDriveResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an education drive",
)
def create_drive(
    payload: EducationDriveCreate,
    db: DbSession,
) -> EducationDriveResponse:
    """Create a new rural education drive."""
    service = DriveService(db)
    drive = service.create_drive(payload)
    return EducationDriveResponse.model_validate(drive)


@router.get(
    "",
    response_model=list[EducationDriveResponse],
    summary="List education drives",
)
def list_drives(
    db: DbSession,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> list[EducationDriveResponse]:
    """List scheduled and past education drives."""
    service = DriveService(db)
    drives = service.list_drives(skip=skip, limit=limit)
    return [EducationDriveResponse.model_validate(drive) for drive in drives]


@router.get(
    "/{drive_id}",
    response_model=EducationDriveResponse,
    summary="Get an education drive by ID",
)
def get_drive(
    drive_id: int,
    db: DbSession,
) -> EducationDriveResponse:
    """Retrieve a single education drive by ID."""
    service = DriveService(db)
    try:
        drive = service.get_drive(drive_id)
    except DriveNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return EducationDriveResponse.model_validate(drive)
