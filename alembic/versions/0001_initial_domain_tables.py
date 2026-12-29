"""Initial domain tables for education drives, students, and registrations.

Revision ID: 0001_initial_domain_tables
Revises:
Create Date: 2026-12-28 18:15:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial_domain_tables"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""
    op.create_table(
        "education_drives",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("location", sa.String(length=255), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="planned",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("capacity > 0", name="ck_education_drives_capacity_positive"),
        sa.CheckConstraint("end_date >= start_date", name="ck_education_drives_date_range"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_education_drives_start_date", "education_drives", ["start_date"])
    op.create_index("ix_education_drives_status", "education_drives", ["status"])

    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("guardian_contact", sa.String(length=100), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("age > 0 AND age <= 120", name="ck_students_age_range"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_students_full_name_age", "students", ["full_name", "age"])
    op.create_index(
        "uq_students_identity",
        "students",
        [
            sa.text("lower(trim(full_name))"),
            "age",
            sa.text("coalesce(guardian_contact, '')"),
        ],
        unique=True,
    )

    op.create_table(
        "registrations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("drive_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["drive_id"], ["education_drives.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("drive_id", "student_id", name="uq_registrations_drive_student"),
        sa.UniqueConstraint("idempotency_key", name="uq_registrations_idempotency_key"),
    )
    op.create_index("ix_registrations_drive_id", "registrations", ["drive_id"])
    op.create_index("ix_registrations_student_id", "registrations", ["student_id"])


def downgrade() -> None:
    """Revert migration."""
    op.drop_index("ix_registrations_student_id", table_name="registrations")
    op.drop_index("ix_registrations_drive_id", table_name="registrations")
    op.drop_table("registrations")

    op.drop_index("uq_students_identity", table_name="students")
    op.drop_index("ix_students_full_name_age", table_name="students")
    op.drop_table("students")

    op.drop_index("ix_education_drives_status", table_name="education_drives")
    op.drop_index("ix_education_drives_start_date", table_name="education_drives")
    op.drop_table("education_drives")
