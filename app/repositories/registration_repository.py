"""Repository for Registration database operations."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.registration import Registration


class RegistrationRepository:
    """Encapsulates persistence operations for student registrations."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, registration: Registration) -> Registration:
        """Stage a new Registration in the current session."""
        self.db.add(registration)
        self.db.flush()
        return registration

    def get_by_id(self, registration_id: int) -> Registration | None:
        """Fetch a registration by primary key with student details loaded."""
        stmt = (
            select(Registration)
            .options(selectinload(Registration.student))
            .where(Registration.id == registration_id)
        )
        return self.db.scalar(stmt)

    def get_by_idempotency_key(self, idempotency_key: str) -> Registration | None:
        """Fetch an existing registration by its idempotency key."""
        stmt = (
            select(Registration)
            .options(selectinload(Registration.student))
            .where(Registration.idempotency_key == idempotency_key)
        )
        return self.db.scalar(stmt)

    def get_by_drive_and_student(self, drive_id: int, student_id: int) -> Registration | None:
        """Fetch an existing registration for a given drive and student."""
        stmt = (
            select(Registration)
            .options(selectinload(Registration.student))
            .where(
                Registration.drive_id == drive_id,
                Registration.student_id == student_id,
            )
        )
        return self.db.scalar(stmt)

    def count_by_drive(self, drive_id: int) -> int:
        """Count total registrations for a drive."""
        stmt = select(func.count()).select_from(Registration).where(
            Registration.drive_id == drive_id
        )
        return int(self.db.scalar(stmt) or 0)

    def list_by_drive(
        self,
        drive_id: int,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Registration]:
        """Return paginated registrations for a drive with student details loaded."""
        stmt = (
            select(Registration)
            .options(selectinload(Registration.student))
            .where(Registration.drive_id == drive_id)
            .order_by(Registration.created_at.asc(), Registration.id.asc())
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())
