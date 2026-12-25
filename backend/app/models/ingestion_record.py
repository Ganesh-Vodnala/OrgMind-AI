
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class IngestionRecord(Base):
    __tablename__ = "ingestion_records"

    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')",
            name="ck_ingestion_records_status",
        ),
        CheckConstraint(
            "sync_status IN "
            "('NOT_STARTED', 'PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')",
            name="ck_ingestion_records_sync_status",
        ),
        CheckConstraint(
            "attempt_count >= 0",
            name="ck_ingestion_records_attempt_count",
        ),
        CheckConstraint(
            "max_attempts > 0",
            name="ck_ingestion_records_max_attempts",
        ),
        Index(
            "ix_ingestion_records_status_created_at",
            "status",
            "created_at",
        ),
        CheckConstraint(
            "sync_attempt_count >= 0",
            name="ck_ingestion_records_sync_attempt_count",
        ),
        CheckConstraint(
            "max_sync_attempts > 0",
            name="ck_ingestion_records_max_sync_attempts",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    source_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    contributor_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    organization_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    source_metadata: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
    )

    sync_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="NOT_STARTED",
    )

    knowledge_source_id: Mapped[int | None] = mapped_column(
        ForeignKey("knowledge_sources.id"),
        nullable=True,
        index=True,
    )

    attempt_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    max_attempts: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=3,
    )

    last_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    last_attempt_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )
    sync_attempt_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    max_sync_attempts: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=5,
    )

    sync_last_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    sync_last_attempt_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )