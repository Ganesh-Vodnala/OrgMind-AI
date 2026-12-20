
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


TEST_DATABASE_NAME = "orgmind_ai_test"

def cleanup_test_records(db, source_id):
    if source_id is None:
        return

    # Identify entities mentioned by this test source.
    entity_ids = db.execute(
        text("""
            SELECT DISTINCT em.entity_id
            FROM entity_mentions em
            JOIN text_chunks tc ON tc.id = em.text_chunk_id
            WHERE tc.knowledge_source_id = :source_id
        """),
        {"source_id": source_id}
    ).scalars().all()

    # Identify relationships supported by this test source.
    relationship_ids = db.execute(
        text("""
            SELECT DISTINCT relationship_id
            FROM relationship_evidence
            WHERE knowledge_source_id = :source_id
        """),
        {"source_id": source_id}
    ).scalars().all()

    # Remove only evidence belonging to this source.
    db.execute(
        text("""
            DELETE FROM relationship_evidence
            WHERE knowledge_source_id = :source_id
        """),
        {"source_id": source_id}
    )

    # Delete a relationship only when no other source supports it.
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

    # Remove only mentions belonging to this source.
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

    # Keep entity rows: they may have aliases or other references.
    # They are harmless isolated test entities in the test database.

    db.commit()


def test_capture_document_persists_entities():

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
    temp_file_path = None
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
        # 2. Create unique synthetic PDF content.
        token = uuid.uuid4().hex[:10]

        content = f"""
        OrgMindTestPerson{token} designed
        OrgMindTestAuthenticationService{token}.

        OrgMindTestAuthenticationService{token} uses
        OrgMindTestRedisCluster{token}.
        """

        temp_directory = tempfile.TemporaryDirectory()
        temp_file_path = Path(temp_directory.name) / f"orgmind_test_{token}.pdf"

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

        # 3. Mock external stores to protect existing data.
        with patch(
            "app.services.capture.capture_service.QdrantService"
        ) as qdrant_class, patch(
            "app.services.capture.capture_service.GraphPersistenceService"
        ) as graph_class:

            qdrant_mock = qdrant_class.return_value
            graph_mock = graph_class.return_value

            service = CaptureService(db)

            # 4. Run the real capture pipeline.
            knowledge_source = service.capture_document(request)

            source_id = knowledge_source.id

            assert source_id is not None

            # 5. Verify PostgreSQL persistence.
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
                    JOIN text_chunks tc ON tc.id = em.text_chunk_id
                    WHERE tc.knowledge_source_id = :source_id
                """),
                {"source_id": source_id}
            ).scalar_one()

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
            print("Relationship evidence:", relationship_count)

            assert chunk_count > 0
            assert mention_count > 0
            assert relationship_count > 0

            # 6. Verify external synchronization calls.
            assert qdrant_mock.create_collection.called
            assert qdrant_mock.upsert_chunks.called
            assert graph_mock.persist_entities.called
            assert graph_mock.persist_relationships.called

            print("\nQdrant synchronization call verified.")
            print("Neo4j entity synchronization call verified.")
            print("Neo4j relationship synchronization call verified.")

        print("\nCAPTURE INTEGRATION TEST PASSED")

    finally:
        # Find source by unique title if capture raised after committing.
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
                cleanup_test_records(db, source_id)
                print("Temporary PostgreSQL test records cleaned up.")
            else:
                db.rollback()
        finally:
            db.close()
            engine.dispose()

            if temp_directory is not None:
                temp_directory.cleanup()


if __name__ == "__main__":
    test_capture_document_persists_entities()
