
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.enums.source_type import SourceType
from app.models.ingestion_record import IngestionRecord
from app.models.knowledge_source import KnowledgeSource


class IngestionService:
    """Manages ingestion and external synchronization lifecycles."""

    INGESTION_STATUSES = {
        "PENDING", "PROCESSING", "COMPLETED", "FAILED"
    }

    SYNC_STATUSES = {
        "NOT_STARTED", "PENDING", "PROCESSING", "COMPLETED", "FAILED"
    }

    @staticmethod
    def _now() -> datetime:
        """Return naive UTC for compatibility with existing DateTime columns."""
        return datetime.now(timezone.utc).replace(tzinfo=None)

    @staticmethod
    def create_record(
        db: Session,
        source_type: SourceType,
        title: str,
        source_metadata: dict | None = None,
        contributor_id: int | None = None,
        organization_id: int | None = None,
        max_attempts: int = 3,
        max_sync_attempts: int = 5,
    ) -> IngestionRecord:

        if max_attempts <= 0:
            raise ValueError("max_attempts must be greater than zero.")

        if max_sync_attempts <= 0:
            raise ValueError(
                "max_sync_attempts must be greater than zero."
            )

        record = IngestionRecord(
            source_type=(
                source_type.value
                if isinstance(source_type, SourceType)
                else str(source_type)
            ),
            title=title,
            source_metadata=source_metadata or {},
            contributor_id=contributor_id,
            organization_id=organization_id,
            status="PENDING",
            sync_status="NOT_STARTED",
            attempt_count=0,
            max_attempts=max_attempts,
            sync_attempt_count=0,
            max_sync_attempts=max_sync_attempts,
        )

        try:
            db.add(record)
            db.commit()
            db.refresh(record)
            return record
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_record(
        db: Session,
        record_id: int,
    ) -> IngestionRecord:

        record = db.get(IngestionRecord, record_id)

        if record is None:
            raise ValueError(
                f"Ingestion record {record_id} was not found."
            )

        return record

    @staticmethod
    def _get_locked_record(
        db: Session,
        record_id: int,
    ) -> IngestionRecord:

        record = (
            db.query(IngestionRecord)
            .filter(IngestionRecord.id == record_id)
            .with_for_update()
            .one_or_none()
        )

        if record is None:
            raise ValueError(
                f"Ingestion record {record_id} was not found."
            )

        return record

    @classmethod
    def _save(
        cls,
        db: Session,
        record: IngestionRecord,
    ) -> IngestionRecord:

        try:
            record.updated_at = cls._now()
            db.commit()
            db.refresh(record)
            return record
        except Exception:
            db.rollback()
            raise

    @classmethod
    def mark_processing(
        cls,
        db: Session,
        record_id: int,
    ) -> IngestionRecord:

        record = cls._get_locked_record(db, record_id)

        if record.status not in {"PENDING", "FAILED"}:
            raise ValueError(
                f"Cannot process ingestion in status {record.status}."
            )

        if record.attempt_count >= record.max_attempts:
            raise ValueError("Maximum ingestion attempts reached.")

        now = cls._now()

        record.status = "PROCESSING"
        record.attempt_count += 1
        record.started_at = record.started_at or now
        record.last_attempt_at = now
        record.last_error = None

        return cls._save(db, record)

    @classmethod
    def mark_completed_in_transaction(
        cls,
        db: Session,
        record_id: int,
        knowledge_source_id: int,
    ) -> IngestionRecord:

        record = cls._get_locked_record(db, record_id)

        if record.status != "PROCESSING":
            raise ValueError(
                "Only processing ingestion can be completed."
            )

        if db.get(KnowledgeSource, knowledge_source_id) is None:
            raise ValueError(
                f"Knowledge source {knowledge_source_id} was not found."
            )

        now = cls._now()

        record.status = "COMPLETED"
        record.knowledge_source_id = knowledge_source_id
        record.completed_at = now
        record.sync_status = "PENDING"
        record.updated_at = now

        db.flush()
        return record

    @classmethod
    def mark_completed(
        cls,
        db: Session,
        record_id: int,
        knowledge_source_id: int,
    ) -> IngestionRecord:

        record = cls.mark_completed_in_transaction(
            db,
            record_id,
            knowledge_source_id,
        )

        try:
            db.commit()
            db.refresh(record)
            return record
        except Exception:
            db.rollback()
            raise

    @classmethod
    def mark_failed(
        cls,
        db: Session,
        record_id: int,
        error: str,
    ) -> IngestionRecord:

        record = cls._get_locked_record(db, record_id)

        if record.status != "PROCESSING":
            raise ValueError(
                "Only processing ingestion can be marked failed."
            )

        record.status = "FAILED"
        record.last_error = str(error)

        return cls._save(db, record)

    @classmethod
    def mark_sync_processing(
        cls,
        db: Session,
        record_id: int,
    ) -> IngestionRecord:

        record = cls._get_locked_record(db, record_id)

        if record.status != "COMPLETED":
            raise ValueError(
                "Ingestion must be completed before synchronization."
            )

        if record.sync_status not in {"PENDING", "FAILED"}:
            raise ValueError(
                f"Cannot synchronize in status {record.sync_status}."
            )

        if record.sync_attempt_count >= record.max_sync_attempts:
            raise ValueError(
                "Maximum synchronization attempts reached."
            )

        record.sync_status = "PROCESSING"
        record.sync_attempt_count += 1
        record.sync_last_attempt_at = cls._now()
        record.sync_last_error = None

        return cls._save(db, record)

    @classmethod
    def mark_sync_completed(
        cls,
        db: Session,
        record_id: int,
    ) -> IngestionRecord:

        record = cls._get_locked_record(db, record_id)

        if record.sync_status != "PROCESSING":
            raise ValueError(
                "Only processing synchronization can be completed."
            )

        record.sync_status = "COMPLETED"
        record.sync_last_error = None

        return cls._save(db, record)

    @classmethod
    def mark_sync_failed(
        cls,
        db: Session,
        record_id: int,
        error: str,
    ) -> IngestionRecord:

        record = cls._get_locked_record(db, record_id)

        if record.sync_status != "PROCESSING":
            raise ValueError(
                "Only processing synchronization can be marked failed."
            )

        record.sync_status = "FAILED"
        record.sync_last_error = str(error)

        return cls._save(db, record)
