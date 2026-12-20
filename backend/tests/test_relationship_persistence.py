
import uuid

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.services.processing.processing_service import ProcessingService
from app.services.entity_persistence_service import EntityPersistenceService
from app.services.relationship_persistence_service import (
    RelationshipPersistenceService
)
from app.services.text_chunk_service import TextChunkService
from app.services.knowledge_source_service import KnowledgeSourceService

from app.models.relationship_evidence import RelationshipEvidence
from app.schemas.knowledge_source import KnowledgeSourceCreate
from app.enums.source_type import SourceType


TEST_DATABASE_NAME = "orgmind_ai_test"

TEST_TEXT = """
Rajesh designed the Authentication Service.
The Authentication Service uses Redis.
"""


def test_relationship_persistence():

    original_url = make_url(settings.DATABASE_URL)
    test_url = original_url.set(database=TEST_DATABASE_NAME)

    engine = create_engine(test_url, pool_pre_ping=True)

    TestSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False
    )

    db = TestSessionLocal()
    source_id = None

    try:
        # 1. Verify database isolation.
        actual_database = db.execute(
            text("SELECT current_database()")
        ).scalar_one()

        print("\nConnected database:", actual_database)

        if actual_database != TEST_DATABASE_NAME:
            raise RuntimeError(
                "Safety check failed: wrong database selected."
            )

        # 2. Process sample text.
        processing_service = ProcessingService()
        processed_document = processing_service.process(TEST_TEXT)

        print("\n=== PROCESSING RESULTS ===")
        print("Chunks:", len(processed_document.chunks))
        print("Entities:", len(processed_document.chunks[0].entities))
        print("Relationships:", len(processed_document.relationships))

        assert len(processed_document.relationships) > 0

        # 3. Create knowledge source.
        knowledge_source = KnowledgeSourceService.create(
            db,
            KnowledgeSourceCreate(
                title=f"Relationship Persistence Test {uuid.uuid4()}",
                source_type=SourceType.DOCUMENT,
                raw_content=processed_document.cleaned_text
            )
        )

        source_id = knowledge_source.id

        # 4. Persist text chunks.
        db_chunks = TextChunkService.create_chunks(
            db,
            knowledge_source.id,
            processed_document.chunks
        )

        # 5. Persist entities.
        EntityPersistenceService.persist_entities(
            db,
            processed_document.chunks,
            db_chunks
        )

        # 6. Persist relationships and their evidence.
        persisted_relationships = (
            RelationshipPersistenceService.persist_relationships(
                db,
                processed_document.relationships,
                knowledge_source.id,
                db_chunks
            )
        )

        # 7. Verify evidence records.
        evidence_records = (
            db.query(RelationshipEvidence)
            .filter(
                RelationshipEvidence.knowledge_source_id
                == knowledge_source.id
            )
            .all()
        )

        linked_evidence = [
            record for record in evidence_records
            if record.text_chunk_id is not None
        ]

        print("\n=== PERSISTENCE RESULTS ===")
        print("Knowledge source ID:", source_id)
        print("Database chunks:", len(db_chunks))
        print("Persisted relationships:", len(persisted_relationships))
        print("Evidence records:", len(evidence_records))
        print("Evidence linked to chunks:", len(linked_evidence))

        for record in evidence_records:
            print(
                record.evidence,
                "| Classification:", record.classification,
                "| Status:", record.verification_status,
                "| Chunk ID:", record.text_chunk_id
            )

        assert len(persisted_relationships) > 0
        assert len(evidence_records) > 0
        assert len(linked_evidence) > 0

        # 8. Verify caller still owns the transaction.
        assert db.in_transaction(), (
            "Expected the caller's transaction to remain active."
        )

        print("\nCaller transaction remains active.")

        # 9. Roll back and verify temporary data is removed.
        db.rollback()

        remaining_sources = db.execute(
            text(
                "SELECT COUNT(*) FROM knowledge_sources WHERE id = :source_id"
            ),
            {"source_id": source_id}
        ).scalar_one()

        assert remaining_sources == 0, (
            "Knowledge source still exists after rollback."
        )

        db.rollback()

        print("Rollback verified.")
        print("\nRELATIONSHIP PERSISTENCE TRANSACTION TEST PASSED")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
        engine.dispose()


if __name__ == "__main__":
    test_relationship_persistence()
