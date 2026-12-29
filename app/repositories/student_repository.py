"""Repository for Student database operations."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.student import Student


class StudentRepository:
    """Encapsulates persistence operations for students."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_identity(
        self,
        full_name: str,
        age: int,
        guardian_contact: str | None,
    ) -> Student | None:
        """Find an existing student by normalized name, age, and guardian contact."""
        stmt = select(Student).where(
            func.lower(func.trim(Student.full_name)) == full_name.strip().lower(),
            Student.age == age,
            func.coalesce(Student.guardian_contact, "") == (guardian_contact or ""),
        )
        return self.db.scalar(stmt)

    def add(self, student: Student) -> Student:
        """Stage a new Student in the current session."""
        self.db.add(student)
        self.db.flush()
        return student
