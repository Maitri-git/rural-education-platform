"""Repository for EducationDrive database operations."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.drive import EducationDrive


class DriveRepository:
    """Encapsulates persistence operations for education drives."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, drive: EducationDrive) -> EducationDrive:
        """Stage a new EducationDrive in the current session."""
        self.db.add(drive)
        self.db.flush()
        return drive

    def get_by_id(self, drive_id: int, *, for_update: bool = False) -> EducationDrive | None:
        """Fetch an EducationDrive by primary key, optionally locking the row."""
        stmt = select(EducationDrive).where(EducationDrive.id == drive_id)
        if for_update:
            stmt = stmt.with_for_update()
        return self.db.scalar(stmt)

    def list_all(self, *, skip: int = 0, limit: int = 100) -> list[EducationDrive]:
        """Return paginated education drives ordered by newest first."""
        stmt = (
            select(EducationDrive)
            .order_by(EducationDrive.start_date.asc(), EducationDrive.id.asc())
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())
