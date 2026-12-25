
import uuid

import pytest

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.enums.source_type import SourceType
from app.models.ingestion_record import IngestionRecord
from app.models.knowledge_source import KnowledgeSource
from app.services.ingestion_service import IngestionService


TEST_DATABASE_NAME = "orgmind_ai_test"


def test_ingestion_lifecycle_and_retry():

    test_url = make_url(settings.DATABASE_URL).set(
        database=TEST_DATABASE_NAME
    )

    engine = create_engine(test_url, pool_pre_ping=True)

    SessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    db = SessionLocal()

    record_id = None
    source_id = None

    try:
        actual_database = db.execute(
            text("SELECT current_database()")
        ).scalar_one()

        assert actual_database == TEST_DATABASE_NAME

        token = uuid.uuid4().hex

        # Create ingestion record.
        record = IngestionService.create_record(
            db=db,
            source_type=SourceType.DOCUMENT,
            title=f"Ingestion test {token}",
            source_metadata={
                "file_extension": ".pdf",
                "test": True,
            },
            contributor_id=101,
            organization_id=201,
            max_attempts=2,
        )

        record_id = record.id

        assert record.status == "PENDING"
        assert record.sync_status == "NOT_STARTED"
        assert record.attempt_count == 0

        # First ingestion attempt.
        record = IngestionService.mark_processing(
            db, record_id
        )

        assert record.status == "PROCESSING"
        assert record.attempt_count == 1

        # Simulate ingestion failure.
        record = IngestionService.mark_failed(
            db,
            record_id,
            "Simulated extraction failure",
        )

        assert record.status == "FAILED"
        assert record.last_error == "Simulated extraction failure"

        # Retry ingestion.
        record = IngestionService.mark_processing(
            db, record_id
        )

        assert record.status == "PROCESSING"
        assert record.attempt_count == 2
        assert record.last_error is None

        # Create a knowledge source for the successful attempt.
        source = KnowledgeSource(
            title=f"Successful source {token}",
            source_type=SourceType.DOCUMENT,
            raw_content="Synthetic test knowledge.",
        )

        db.add(source)
        db.commit()
        db.refresh(source)

        source_id = source.id

        # Mark PostgreSQL ingestion completed.
        record = IngestionService.mark_completed(
            db,
            record_id,
            source_id,
        )

        assert record.status == "COMPLETED"
        assert record.knowledge_source_id == source_id
        assert record.sync_status == "PENDING"

        # External synchronization lifecycle.
        record = IngestionService.mark_sync_processing(
            db, record_id
        )

        assert record.sync_status == "PROCESSING"

        record = IngestionService.mark_sync_completed(
            db, record_id
        )

        assert record.sync_status == "COMPLETED"

        # Verify retry limit.
        with pytest.raises(ValueError):
            IngestionService.mark_processing(
                db, record_id
            )

        # Verify completed record cannot be failed.
        with pytest.raises(ValueError):
            IngestionService.mark_failed(
                db, record_id, "Invalid transition"
            )

        # Verify persistence after separate commits.
        persisted = IngestionService.get_record(
            db, record_id
        )

        assert persisted.status == "COMPLETED"
        assert persisted.sync_status == "COMPLETED"
        assert persisted.attempt_count == 2

        print("\nINGESTION LIFECYCLE TEST PASSED")
        print("Retry attempts:", persisted.attempt_count)
        print("Ingestion status:", persisted.status)
        print("Sync status:", persisted.sync_status)

    finally:
        if record_id is not None:
            db.query(IngestionRecord).filter(
                IngestionRecord.id == record_id
            ).delete(synchronize_session=False)

        if source_id is not None:
            db.query(KnowledgeSource).filter(
                KnowledgeSource.id == source_id
            ).delete(synchronize_session=False)

        db.commit()
        db.close()
        engine.dispose()


def test_ingestion_completion_is_atomic():

    test_url = make_url(settings.DATABASE_URL).set(
        database=TEST_DATABASE_NAME
    )

    engine = create_engine(test_url, pool_pre_ping=True)

    SessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    db = SessionLocal()

    record_id = None
    source_id = None

    try:
        assert db.execute(
            text("SELECT current_database()")
        ).scalar_one() == TEST_DATABASE_NAME

        token = uuid.uuid4().hex

        record = IngestionService.create_record(
            db=db,
            source_type=SourceType.DOCUMENT,
            title=f"Atomic test {token}",
        )
        record_id = record.id

        IngestionService.mark_processing(db, record_id)

        # Simulate successful knowledge persistence,
        # followed by a failure before the transaction commits.
        source = KnowledgeSource(
            title=f"Atomic source {token}",
            source_type=SourceType.DOCUMENT,
            raw_content="Atomic transaction test.",
        )

        db.add(source)
        db.flush()
        source_id = source.id

        IngestionService.mark_completed_in_transaction(
            db,
            record_id,
            source_id,
        )

        assert record.status == "COMPLETED"

        # Simulate transaction failure.
        db.rollback()

        # Both changes must have rolled back.
        persisted = IngestionService.get_record(db, record_id)

        assert persisted.status == "PROCESSING"
        assert persisted.knowledge_source_id is None

        assert db.get(KnowledgeSource, source_id) is None

        print("Atomic rollback verified.")

    finally:
        db.rollback()

        if record_id is not None:
            db.query(IngestionRecord).filter(
                IngestionRecord.id == record_id
            ).delete(synchronize_session=False)

        if source_id is not None:
            db.query(KnowledgeSource).filter(
                KnowledgeSource.id == source_id
            ).delete(synchronize_session=False)

        db.commit()
        db.close()
        engine.dispose()


def test_sync_failure_and_retry():

    test_url = make_url(settings.DATABASE_URL).set(
        database=TEST_DATABASE_NAME
    )
    engine = create_engine(test_url, pool_pre_ping=True)
    SessionLocal = sessionmaker(bind=engine, autoflush=False)
    db = SessionLocal()

    record_id = None
    source_id = None

    try:
        assert db.execute(
            text("SELECT current_database()")
        ).scalar_one() == TEST_DATABASE_NAME

        token = uuid.uuid4().hex

        record = IngestionService.create_record(
            db=db,
            source_type=SourceType.DOCUMENT,
            title=f"Sync retry test {token}",
            max_sync_attempts=2,
        )
        record_id = record.id

        IngestionService.mark_processing(db, record_id)

        source = KnowledgeSource(
            title=f"Sync source {token}",
            source_type=SourceType.DOCUMENT,
            raw_content="Synchronization retry test.",
        )
        db.add(source)
        db.commit()
        db.refresh(source)
        source_id = source.id

        IngestionService.mark_completed(
            db, record_id, source_id
        )

        IngestionService.mark_sync_processing(db, record_id)

        failed = IngestionService.mark_sync_failed(
            db, record_id, "Simulated Qdrant failure"
        )

        assert failed.status == "COMPLETED"
        assert failed.sync_status == "FAILED"
        assert failed.sync_last_error == "Simulated Qdrant failure"
        assert failed.last_error is None
        assert failed.sync_attempt_count == 1
        assert failed.attempt_count == 1
        # Retry synchronization without reprocessing ingestion.
        retried = IngestionService.mark_sync_processing(
            db, record_id
        )
        assert retried.sync_status == "PROCESSING"
        assert retried.status == "COMPLETED"

        completed = IngestionService.mark_sync_completed(
            db, record_id
        )

        assert completed.sync_status == "COMPLETED"
        assert completed.status == "COMPLETED"
        assert completed.sync_last_error is None
        assert completed.sync_attempt_count == 2
        assert completed.attempt_count == 1
        # A third synchronization attempt must be rejected.
        with pytest.raises(ValueError):
            IngestionService.mark_sync_processing(db, record_id)

        persisted = IngestionService.get_record(db, record_id)

        assert persisted.status == "COMPLETED"
        assert persisted.sync_status == "COMPLETED"
        assert persisted.sync_attempt_count == 2
        assert persisted.attempt_count == 1
        print("Synchronization failure and retry verified.")

    finally:
        db.rollback()

        if record_id is not None:
            db.query(IngestionRecord).filter(
                IngestionRecord.id == record_id
            ).delete(synchronize_session=False)

        if source_id is not None:
            db.query(KnowledgeSource).filter(
                KnowledgeSource.id == source_id
            ).delete(synchronize_session=False)

        db.commit()
        db.close()
        engine.dispose()
