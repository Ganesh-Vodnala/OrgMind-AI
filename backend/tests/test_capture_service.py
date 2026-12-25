
import tempfile
import uuid
import fitz

from pathlib import Path
from unittest.mock import patch

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.services.capture.capture_service import CaptureService
from app.schemas.capture.capture_request import CaptureDocumentRequest

from app.engines.processing.models.entity import Entity
from app.engines.processing.models.fact import Fact
from app.engines.processing.models.relationship import Relationship

from app.engines.processing.entity_extractors.implementations.ai_entity_extractor import (
    AIEntityExtractor
)
from app.engines.processing.relationship_extractors.implementations.ai_relationship_extractor import (
    AIRelationshipExtractor
)
from app.engines.processing.fact_extractors.implementations.ai_fact_extractor import (
    AIFactExtractor
)


TEST_DATABASE_NAME = "orgmind_ai_test"



def cleanup_test_records(db, source_id, document_title=None):

    if source_id is not None:
        db.execute(
            text("""
                DELETE FROM ingestion_records
                WHERE knowledge_source_id = :source_id
            """),
            {"source_id": source_id}
        )

        relationship_ids = db.execute(
            text("""
                SELECT DISTINCT relationship_id
                FROM relationship_evidence
                WHERE knowledge_source_id = :source_id
            """),
            {"source_id": source_id}
        ).scalars().all()

        db.execute(
            text("""
                DELETE FROM relationship_evidence
                WHERE knowledge_source_id = :source_id
            """),
            {"source_id": source_id}
        )

        for relationship_id in relationship_ids:
            db.execute(
                text("""
                    DELETE FROM relationships
                    WHERE id = :relationship_id
                    AND NOT EXISTS (
                        SELECT 1
                        FROM relationship_evidence
                        WHERE relationship_id = :relationship_id
                    )
                """),
                {"relationship_id": relationship_id}
            )

        db.execute(
            text("""
                DELETE FROM facts
                WHERE knowledge_source_id = :source_id
            """),
            {"source_id": source_id}
        )

        db.execute(
            text("""
                DELETE FROM entity_mentions
                WHERE text_chunk_id IN (
                    SELECT id FROM text_chunks
                    WHERE knowledge_source_id = :source_id
                )
            """),
            {"source_id": source_id}
        )

        db.execute(
            text("""
                DELETE FROM text_chunks
                WHERE knowledge_source_id = :source_id
            """),
            {"source_id": source_id}
        )

        db.execute(
            text("""
                DELETE FROM knowledge_sources
                WHERE id = :source_id
            """),
            {"source_id": source_id}
        )

    elif document_title is not None:
        db.execute(
            text("""
                DELETE FROM ingestion_records
                WHERE title = :title
            """),
            {"title": document_title}
        )

    db.commit()


def test_capture_document_persists_entities():

    original_url = make_url(settings.DATABASE_URL)

    test_url = original_url.set(
        database=TEST_DATABASE_NAME
    )

    engine = create_engine(
        test_url,
        pool_pre_ping=True
    )

    TestSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False
    )

    db = TestSessionLocal()

    source_id = None
    document_title = None
    temp_directory = None

    try:

        # 1. Verify database isolation.
        actual_database = db.execute(
            text("SELECT current_database()")
        ).scalar_one()

        print("\nConnected database:", actual_database)

        if actual_database != TEST_DATABASE_NAME:
            raise RuntimeError("Wrong database selected.")

        # 2. Create unique synthetic document content.
        token = uuid.uuid4().hex[:10]

        person = f"OrgMindTestPerson{token}"

        authentication = (
            f"OrgMindTestAuthenticationService{token}"
        )

        redis = f"OrgMindTestRedisCluster{token}"

        content = f"""
        {person} designed
        {authentication}.

        {authentication} uses
        {redis}.
        """

        # 3. Deterministic AI entity extraction.
        def controlled_entity_extraction(source_text):

            entity_names = [
                (person, "PERSON"),
                (authentication, "SYSTEM"),
                (redis, "SYSTEM")
            ]

            entities = []

            for name, entity_type in entity_names:

                start = 0

                while True:
                    start = source_text.find(name, start)

                    if start < 0:
                        break

                    entities.append(
                        Entity(
                            text=name,
                            entity_type=entity_type,
                            start_offset=start,
                            end_offset=start + len(name)
                        )
                    )

                    start += len(name)

            return entities

        # 4. Deterministic AI relationship extraction.
        def controlled_relationship_extraction(
            source_text,
            entities
        ):
            authentication_start = source_text.rfind(
                authentication
            )

            authentication_entity = next(
                entity
                for entity in entities
                if (
                    entity.text == authentication
                    and entity.start_offset == authentication_start
                )
            )

            redis_start = source_text.find(
                redis,
                authentication_start
            )

            redis_entity = next(
                entity
                for entity in entities
                if entity.text == redis
                and entity.start_offset == redis_start
            )

            evidence = source_text[
                authentication_start:
                redis_start + len(redis)
            ].strip()

            return [
                Relationship(
                    source_entity=authentication_entity,
                    target_entity=redis_entity,
                    relationship_type="USES",
                    confidence=1.0,
                    evidence=evidence
                )
            ]

        # 5. Deterministic AI fact extraction.
        def controlled_fact_extraction(source_text):

            start = source_text.find(person)

            end = (
                source_text.find(authentication, start)
                + len(authentication)
            )

            evidence = source_text[start:end].strip()

            return [
                Fact(
                    text=f"{person} designed {authentication}",
                    confidence=0.95,
                    evidence=evidence
                )
            ]

        # 6. Create a temporary PDF.
        temp_directory = tempfile.TemporaryDirectory()

        temp_file_path = (
            Path(temp_directory.name)
            / f"orgmind_test_{token}.pdf"
        )

        with fitz.open() as pdf:

            page = pdf.new_page()

            page.insert_textbox(
                fitz.Rect(50, 50, 550, 750),
                content,
                fontsize=12
            )

            pdf.save(str(temp_file_path))

        document_title = temp_file_path.name

        request = CaptureDocumentRequest(
            file_path=str(temp_file_path),
            original_filename=document_title
        )


        with patch(
            "app.services.capture.capture_service.QdrantService"
        ) as qdrant_class, patch(
            "app.services.capture.capture_service.GraphPersistenceService"
        ) as graph_class, patch.object(
            AIEntityExtractor,
            "extract",
            new=staticmethod(controlled_entity_extraction)
        ), patch.object(
            AIRelationshipExtractor,
            "extract",
            new=staticmethod(controlled_relationship_extraction)
        ), patch.object(
            AIFactExtractor,
            "extract",
            new=staticmethod(controlled_fact_extraction)
        ), patch(
            "app.services.entity_similarity_service.EntitySimilarityService.find_similar_entities",
            return_value=[]
        ):


            qdrant_mock = qdrant_class.return_value
            graph_mock = graph_class.return_value

            service = CaptureService(db)

            # 8. Run the real capture pipeline.
            knowledge_source = service.capture_document(
                request
            )

            source_id = knowledge_source.id

            assert source_id is not None

            # 9. Verify PostgreSQL persistence.
            chunk_count = db.execute(
                text("""
                    SELECT COUNT(*)
                    FROM text_chunks
                    WHERE knowledge_source_id = :source_id
                """),
                {"source_id": source_id}
            ).scalar_one()

            mention_count = db.execute(
                text("""
                    SELECT COUNT(*)
                    FROM entity_mentions em
                    JOIN text_chunks tc
                        ON tc.id = em.text_chunk_id
                    WHERE tc.knowledge_source_id = :source_id
                """),
                {"source_id": source_id}
            ).scalar_one()

            fact_count = db.execute(
                text("""
                    SELECT COUNT(*)
                    FROM facts
                    WHERE knowledge_source_id = :source_id
                """),
                {"source_id": source_id}
            ).scalar_one()

            # 10. Verify fact-to-chunk provenance.
            invalid_fact_links = db.execute(
                text("""
                    SELECT COUNT(*)
                    FROM facts f
                    LEFT JOIN text_chunks tc
                        ON tc.id = f.text_chunk_id
                    WHERE f.knowledge_source_id = :source_id
                    AND (
                        f.text_chunk_id IS NULL
                        OR tc.id IS NULL
                        OR tc.knowledge_source_id != f.knowledge_source_id
                    )
                """),
                {"source_id": source_id}
            ).scalar_one()

            assert invalid_fact_links == 0, (
                f"Found {invalid_fact_links} invalid fact-to-chunk links"
            )

            relationship_count = db.execute(
                text("""
                    SELECT COUNT(*)
                    FROM relationship_evidence
                    WHERE knowledge_source_id = :source_id
                """),
                {"source_id": source_id}
            ).scalar_one()

            print("\n=== CAPTURE RESULTS ===")
            print("Knowledge source ID:", source_id)
            print("Chunks:", chunk_count)
            print("Entity mentions:", mention_count)
            print("Facts:", fact_count)
            print("Relationship evidence:", relationship_count)

            assert chunk_count > 0
            assert mention_count >= 3
            assert fact_count > 0
            assert relationship_count >= 1

            print("Fact-to-chunk provenance verified.")

            # 11. Verify external synchronization calls.
            assert qdrant_mock.create_collection.called
            assert qdrant_mock.upsert_chunks.called

            assert graph_mock.persist_entities.called
            assert graph_mock.persist_relationships.called

            print("\nQdrant synchronization call verified.")
            print("Neo4j entity synchronization call verified.")
            print("Neo4j relationship synchronization call verified.")

                        # 12. Simulate a previous external synchronization failure.
            ingestion_id = db.execute(
                text("""
                    SELECT id
                    FROM ingestion_records
                    WHERE knowledge_source_id = :source_id
                """),
                {"source_id": source_id},
            ).scalar_one()

            db.execute(
                text("""
                    UPDATE ingestion_records
                    SET sync_status = 'FAILED',
                        sync_last_error = 'Simulated previous failure'
                    WHERE id = :ingestion_id
                """),
                {"ingestion_id": ingestion_id},
            )
            db.commit()

            # 13. Retry using stored PostgreSQL data.
            with patch(
                "app.services.capture.capture_service.LocalEmbeddingGenerator.generate",
                side_effect=lambda texts: [
                    [0.1] * 384 for _ in texts
                ],
            ):
                with patch.object(
                    service.processing_service,
                    "process",
                    wraps=service.processing_service.process,
                ) as process_mock:
                    retry_result = service.retry_external_sync(
                        ingestion_id
                    )

                    process_mock.assert_not_called()

            assert retry_result.sync_status == "COMPLETED"
            assert retry_result.status == "COMPLETED"
            assert retry_result.sync_last_error is None

            # Verify that synchronization ran again.
            assert qdrant_mock.upsert_chunks.call_count == 2
            assert graph_mock.persist_entities.call_count == 2
            assert graph_mock.persist_relationships.call_count == 2

            print("External synchronization retry verified.")
            print("Document extraction was not repeated.")
        print("\nCAPTURE INTEGRATION TEST PASSED")

    finally:

        # Find source by unique title if capture raised
        # after committing.
        if source_id is None and document_title is not None:

            source_id = db.execute(
                text("""
                    SELECT id
                    FROM knowledge_sources
                    WHERE title = :title
                """),
                {"title": document_title}
            ).scalar_one_or_none()

        try:

            if source_id is not None:

                cleanup_test_records(
                    db,
                    source_id,
                    document_title
                )

                print(
                    "Temporary PostgreSQL test records cleaned up."
                )

            else:
                db.rollback()

        finally:

            db.close()
            engine.dispose()

            if temp_directory is not None:
                temp_directory.cleanup()


if __name__ == "__main__":
    test_capture_document_persists_entities()
