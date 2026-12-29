"""Service layer for managing education drives."""

from sqlalchemy.orm import Session

from app.models.drive import EducationDrive
from app.repositories.drive_repository import DriveRepository
from app.schemas.drive import EducationDriveCreate
from app.services.exceptions import DriveNotFoundError


class DriveService:
    """Coordinates education drive creation and retrieval."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.drives = DriveRepository(db)

    def create_drive(self, data: EducationDriveCreate) -> EducationDrive:
        """Persist and return a new education drive."""
        drive = EducationDrive(
            title=data.title,
            description=data.description,
            location=data.location,
            start_date=data.start_date,
            end_date=data.end_date,
            capacity=data.capacity,
            status=data.status.value,
        )
        try:
            self.drives.add(drive)
            self.db.commit()
            self.db.refresh(drive)
            return drive
        except Exception:
            self.db.rollback()
            raise

    def list_drives(self, *, skip: int = 0, limit: int = 100) -> list[EducationDrive]:
        """List education drives with pagination."""
        return self.drives.list_all(skip=skip, limit=limit)

    def get_drive(self, drive_id: int) -> EducationDrive:
        """Retrieve an education drive or raise DriveNotFoundError."""
        drive = self.drives.get_by_id(drive_id)
        if drive is None:
            raise DriveNotFoundError(f"Education drive {drive_id} not found.")
        return drive
