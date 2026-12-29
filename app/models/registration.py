"""Registration SQLAlchemy ORM model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.drive import EducationDrive
    from app.models.student import Student


class Registration(Base):
    """Links a student to an education drive with idempotency tracking."""

    __tablename__ = "registrations"
    __table_args__ = (
        UniqueConstraint("drive_id", "student_id", name="uq_registrations_drive_student"),
        UniqueConstraint("idempotency_key", name="uq_registrations_idempotency_key"),
        Index("ix_registrations_drive_id", "drive_id"),
        Index("ix_registrations_student_id", "student_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    drive_id: Mapped[int] = mapped_column(
        ForeignKey("education_drives.id", ondelete="CASCADE"),
        nullable=False,
    )
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
    )
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    drive: Mapped["EducationDrive"] = relationship(back_populates="registrations")
    student: Mapped["Student"] = relationship(back_populates="registrations")
