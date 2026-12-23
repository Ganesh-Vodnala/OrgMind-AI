
import logging

from sqlalchemy.orm import Session

from app.engines.capture.collectors.document_collector import DocumentCollector
from app.schemas.capture.capture_request import CaptureDocumentRequest
from app.schemas.knowledge_source import KnowledgeSourceCreate
from app.services.knowledge_source_service import KnowledgeSourceService
from app.services.processing.processing_service import ProcessingService
from app.services.text_chunk_service import TextChunkService
from app.services.entity_persistence_service import EntityPersistenceService
from app.services.relationship_persistence_service import (
    RelationshipPersistenceService
)
from app.services.graph_persistence_service import GraphPersistenceService
from app.services.vector_store.qdrant_service import QdrantService
from app.services.fact_persistence_service import (
    FactPersistenceService
)

logger = logging.getLogger(__name__)


class CaptureService:

    def __init__(self, db: Session):
        self.db = db
        self.document_collector = DocumentCollector()
        self.processing_service = ProcessingService()
        self.knowledge_source_service = KnowledgeSourceService()
        self.text_chunk_service = TextChunkService()
        self.fact_persistence_service = FactPersistenceService()
        self.entity_persistence_service = EntityPersistenceService()
        self.relationship_persistence_service = (
            RelationshipPersistenceService()
        )
        self.graph_persistence_service = GraphPersistenceService()
        self.qdrant_service = QdrantService()
        self.qdrant_service.create_collection()

    def capture_document(self, request: CaptureDocumentRequest):

        # Step 1: Collect and process the document.
        capture_result = self.document_collector.collect(
            request.file_path,
            original_filename=request.original_filename,
        )

        processed_document = self.processing_service.process(
            capture_result.content
        )
        # Step 2: Prepare the knowledge source.
        knowledge_source_data = KnowledgeSourceCreate(
            title=capture_result.title,
            source_type=capture_result.source_type,
            raw_content=processed_document.cleaned_text
        )

        try:
            # Step 3: Persist all PostgreSQL records in one transaction.
            knowledge_source = self.knowledge_source_service.create(
                self.db,
                knowledge_source_data
            )

            db_chunks = self.text_chunk_service.create_chunks(
                self.db,
                knowledge_source.id,
                processed_document.chunks
            )
            self.fact_persistence_service.persist_facts(
                db=self.db,
                knowledge_source_id=knowledge_source.id,
                facts=processed_document.facts,
                db_chunks=db_chunks
            )

            resolved_entities = (
                self.entity_persistence_service.persist_entities(
                    self.db,
                    processed_document.chunks,
                    db_chunks
                )
            )

            resolved_relationships = (
                self.relationship_persistence_service.persist_relationships(
                    self.db,
                    processed_document.relationships,
                    knowledge_source.id,
                    db_chunks
                )
            )

            # Commit PostgreSQL exactly once.
            self.db.commit()
            self.db.refresh(knowledge_source)

        except Exception:
            self.db.rollback()
            logger.exception(
                "PostgreSQL document persistence failed."
            )
            raise

        # Step 4: Prepare Qdrant data using committed database IDs.
        qdrant_chunks = []

        for processed_chunk, db_chunk in zip(
            processed_document.chunks,
            db_chunks
        ):
            qdrant_chunks.append(
                {
                    "chunk_id": db_chunk.id,
                    "knowledge_source_id": knowledge_source.id,
                    "chunk_index": processed_chunk.chunk_index,
                    "content": processed_chunk.content,
                    "embedding": processed_chunk.embedding
                }
            )

        # Step 5: Synchronize external stores after PostgreSQL commits.
        try:
            self.qdrant_service.upsert_chunks(qdrant_chunks)

            self.graph_persistence_service.persist_entities(
                resolved_entities
            )

            self.graph_persistence_service.persist_relationships(
                resolved_relationships
            )

        except Exception as exc:
            logger.exception(
                "Document %s was saved in PostgreSQL, but external "
                "store synchronization failed.",
                knowledge_source.id
            )

            raise RuntimeError(
                f"Document {knowledge_source.id} was saved in PostgreSQL, "
                "but Qdrant/Neo4j synchronization failed. "
                "External synchronization must be retried."
            ) from exc

        return knowledge_source
