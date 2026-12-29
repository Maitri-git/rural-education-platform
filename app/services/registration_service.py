"""Service layer for retry-safe student registrations."""

import hashlib
import json

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.registration import Registration
from app.models.student import Student
from app.repositories.drive_repository import DriveRepository
from app.repositories.registration_repository import RegistrationRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.registration import RegistrationCreate
from app.services.exceptions import (
    DriveCapacityExceededError,
    DriveNotFoundError,
    DriveUnavailableError,
    DuplicateRegistrationError,
    IdempotencyConflictError,
)


def compute_request_hash(drive_id: int, data: RegistrationCreate) -> str:
    """Compute a deterministic SHA-256 digest of the registration target and payload."""
    canonical_payload = {
        "drive_id": drive_id,
        "full_name": data.full_name.strip().lower(),
        "age": data.age,
        "guardian_contact": data.guardian_contact,
    }
    encoded = json.dumps(canonical_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class RegistrationService:
    """Handles idempotent, concurrency-safe student registration for drives."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.drives = DriveRepository(db)
        self.students = StudentRepository(db)
        self.registrations = RegistrationRepository(db)

    def register_student(
        self,
        *,
        drive_id: int,
        idempotency_key: str,
        data: RegistrationCreate,
    ) -> Registration:
        """Register a student for a drive, returning original registration on identical retry."""
        normalized_key = idempotency_key.strip()
        request_hash = compute_request_hash(drive_id, data)

        existing_by_key = self.registrations.get_by_idempotency_key(normalized_key)
        if existing_by_key is not None:
            if existing_by_key.request_hash != request_hash:
                raise IdempotencyConflictError(
                    "Idempotency-Key was already used with a different request payload."
                )
            return existing_by_key

        drive = self.drives.get_by_id(drive_id, for_update=True)
        if drive is None:
            raise DriveNotFoundError(f"Education drive {drive_id} not found.")

        if drive.status in ("cancelled", "completed"):
            raise DriveUnavailableError(
                f"Education drive {drive_id} is {drive.status} and cannot accept registrations."
            )

        student = self._get_or_create_student(data)

        existing_registration = self.registrations.get_by_drive_and_student(drive.id, student.id)
        if existing_registration is not None:
            raise DuplicateRegistrationError(
                f"Student {student.id} is already registered for drive {drive.id}."
            )

        if self.registrations.count_by_drive(drive.id) >= drive.capacity:
            raise DriveCapacityExceededError(
                f"Education drive {drive.id} has reached its capacity of {drive.capacity}."
            )

        registration = Registration(
            drive_id=drive.id,
            student_id=student.id,
            idempotency_key=normalized_key,
            request_hash=request_hash,
        )

        try:
            self.registrations.add(registration)
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            return self._resolve_integrity_conflict(
                exc=exc,
                drive_id=drive_id,
                idempotency_key=normalized_key,
                request_hash=request_hash,
                data=data,
            )
        except Exception:
            self.db.rollback()
            raise

        created = self.registrations.get_by_id(registration.id)
        if created is None:
            raise RuntimeError("Created registration could not be reloaded.")
        return created

    def list_drive_registrations(
        self,
        *,
        drive_id: int,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Registration]:
        """List registrations for a drive or raise DriveNotFoundError if drive is missing."""
        drive = self.drives.get_by_id(drive_id)
        if drive is None:
            raise DriveNotFoundError(f"Education drive {drive_id} not found.")
        return self.registrations.list_by_drive(drive_id, skip=skip, limit=limit)

    def _get_or_create_student(self, data: RegistrationCreate) -> Student:
        """Return an existing matching student or create one inside a savepoint."""
        student = self.students.get_by_identity(
            data.full_name,
            data.age,
            data.guardian_contact,
        )
        if student is not None:
            return student

        try:
            with self.db.begin_nested():
                student = Student(
                    full_name=data.full_name,
                    age=data.age,
                    guardian_contact=data.guardian_contact,
                )
                self.students.add(student)
                return student
        except IntegrityError:
            existing_student = self.students.get_by_identity(
                data.full_name,
                data.age,
                data.guardian_contact,
            )
            if existing_student is not None:
                return existing_student
            raise

    def _resolve_integrity_conflict(
        self,
        *,
        exc: IntegrityError,
        drive_id: int,
        idempotency_key: str,
        request_hash: str,
        data: RegistrationCreate,
    ) -> Registration:
        """Disambiguate concurrent unique constraint violations after rollback."""
        existing_by_key = self.registrations.get_by_idempotency_key(idempotency_key)
        if existing_by_key is not None:
            if existing_by_key.request_hash != request_hash:
                raise IdempotencyConflictError(
                    "Idempotency-Key was already used with a different request payload."
                ) from exc
            return existing_by_key

        student = self.students.get_by_identity(
            data.full_name,
            data.age,
            data.guardian_contact,
        )
        if student is not None:
            existing_reg = self.registrations.get_by_drive_and_student(drive_id, student.id)
            if existing_reg is not None:
                raise DuplicateRegistrationError(
                    f"Student {student.id} is already registered for drive {drive_id}."
                ) from exc

        raise exc
