
import uuid

import app.models

from app.database.database import SessionLocal

from app.models.knowledge_source import KnowledgeSource
from app.models.text_chunk import TextChunk
from app.models.entity_mention import EntityMention

from app.engines.processing.models.text_chunk import (
    TextChunk as ProcessingTextChunk
)
from app.engines.processing.models.entity import (
    Entity as ProcessingEntity
)

from app.services.entity_persistence_service import (
    EntityPersistenceService
)

from app.enums.source_type import SourceType


def test_entity_persistence_service():

    db = SessionLocal()
    test_title = f"Entity Persistence Test {uuid.uuid4()}"

    try:
        knowledge_source = KnowledgeSource(
            title=test_title,
            source_type=SourceType.DOCUMENT,
            raw_content="Redis is used for caching. REDIS is fast."
        )

        db.add(knowledge_source)
        db.flush()

        db_chunk = TextChunk(
            knowledge_source_id=knowledge_source.id,
            content="Redis is used for caching. REDIS is fast.",
            chunk_index=0,
            start_offset=0,
            end_offset=42
        )

        db.add(db_chunk)
        db.flush()

        processing_chunk = ProcessingTextChunk(
            content="Redis is used for caching. REDIS is fast.",
            chunk_index=0,
            start_offset=0,
            end_offset=42
        )

        processing_chunk.entities = [
            ProcessingEntity(
                text="Redis",
                entity_type="TECHNOLOGY",
                start_offset=0,
                end_offset=5
            ),
            ProcessingEntity(
                text="REDIS",
                entity_type="TECHNOLOGY",
                start_offset=28,
                end_offset=33
            )
        ]

        processing_chunk.id = db_chunk.id

        entities = EntityPersistenceService.persist_entities(
            db=db,
            processing_chunks=[processing_chunk],
            db_chunks=[db_chunk]
        )

        assert len(entities) == 2
        assert entities[0].id == entities[1].id

        mentions = (
            db.query(EntityMention)
            .filter(
                EntityMention.text_chunk_id == db_chunk.id
            )
            .all()
        )

        assert len(mentions) == 2

        assert {
            mention.text for mention in mentions
        } == {"Redis", "REDIS"}

        # The service must not commit the caller's transaction.
        assert db.in_transaction()

        source_id = knowledge_source.id

        print("\nPersisted entity:", entities[0].name)
        print("Entity ID:", entities[0].id)
        print("Mention count:", len(mentions))
        print("Caller transaction remains active.")

        # Verify caller-controlled rollback.
        db.rollback()

        assert db.query(KnowledgeSource).filter(
            KnowledgeSource.id == source_id
        ).first() is None

        print("\nENTITY PERSISTENCE TRANSACTION TEST PASSED")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    test_entity_persistence_service()
