"""Student SQLAlchemy ORM model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.registration import Registration


class Student(Base):
    """Represents a student participating in rural education drives."""

    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint("age > 0 AND age <= 120", name="ck_students_age_range"),
        Index("ix_students_full_name_age", "full_name", "age"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    guardian_contact: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    registrations: Mapped[list["Registration"]] = relationship(
        back_populates="student",
        cascade="all, delete-orphan",
    )


Index(
    "uq_students_identity",
    func.lower(func.trim(Student.full_name)),
    Student.age,
    func.coalesce(Student.guardian_contact, ""),
    unique=True,
)
