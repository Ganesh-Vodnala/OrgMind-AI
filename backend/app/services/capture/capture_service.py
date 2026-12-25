
import logging
import tempfile
from pathlib import Path
from sqlalchemy.orm import Session

from app.engines.capture.collectors.document_collector import DocumentCollector
from app.enums.source_type import SourceType
from app.schemas.capture.capture_request import CaptureDocumentRequest
from app.schemas.knowledge_source import KnowledgeSourceCreate

from app.services.ingestion_service import IngestionService
from app.services.knowledge_source_service import KnowledgeSourceService
from app.services.processing.processing_service import ProcessingService
from app.services.text_chunk_service import TextChunkService
from app.services.entity_persistence_service import EntityPersistenceService
from app.services.relationship_persistence_service import (
    RelationshipPersistenceService,
)
from app.services.graph_persistence_service import GraphPersistenceService
from app.services.vector_store.qdrant_service import QdrantService
from app.services.fact_persistence_service import FactPersistenceService

from app.models.knowledge_source import KnowledgeSource
from app.models.entity import Entity
from app.models.relationship import Relationship
from app.models.entity_mention import EntityMention
from app.models.relationship_evidence import RelationshipEvidence
from app.models.text_chunk import TextChunk

from app.engines.processing.embedders.implementations.local_embedding_generator import (
    LocalEmbeddingGenerator,
)
logger = logging.getLogger(__name__)


class CaptureService:

    def __init__(self, db: Session):
        self.db = db

        self.document_collector = DocumentCollector()
        self.processing_service = ProcessingService()
        self.knowledge_source_service = KnowledgeSourceService()
        self.text_chunk_service = TextChunkService()

        self.ingestion_service = IngestionService

        self.fact_persistence_service = FactPersistenceService()
        self.entity_persistence_service = EntityPersistenceService()
        self.relationship_persistence_service = (
            RelationshipPersistenceService()
        )

        self.graph_persistence_service = GraphPersistenceService()
        self.qdrant_service = QdrantService()

    def _mark_ingestion_failed(
        self,
        ingestion_id: int,
        error: Exception,
    ) -> None:
        """Record a processing failure without hiding the original error."""

        try:
            record = self.ingestion_service.get_record(
                self.db,
                ingestion_id,
            )

            if record.status == "PROCESSING":
                self.ingestion_service.mark_failed(
                    self.db,
                    ingestion_id,
                    str(error),
                )

        except Exception:
            logger.exception(
                "Could not record ingestion failure for record %s.",
                ingestion_id,
            )

    def _mark_sync_failed(
        self,
        ingestion_id: int,
        error: Exception,
    ) -> None:
        """Record an external synchronization failure."""

        try:
            record = self.ingestion_service.get_record(
                self.db,
                ingestion_id,
            )

            if record.sync_status == "PROCESSING":
                self.ingestion_service.mark_sync_failed(
                    self.db,
                    ingestion_id,
                    str(error),
                )

        except Exception:
            logger.exception(
                "Could not record synchronization failure for record %s.",
                ingestion_id,
            )

    def capture_document(
        self,
        request: CaptureDocumentRequest,
    ):
        # Step 1: Create a durable ingestion record.

        ingestion_record = self.ingestion_service.create_record(
            db=self.db,
            source_type=request.source_type,
            title=request.original_filename,
            source_metadata={
                "original_filename": request.original_filename,
                "capture_method": request.capture_method,
            },
            contributor_id=request.uploaded_by,
        )

        ingestion_id = ingestion_record.id

        # Step 2: Start the ingestion attempt.

        self.ingestion_service.mark_processing(
            self.db,
            ingestion_id,
        )

        # Step 3: Collect, process and persist PostgreSQL records.

        try:
            capture_result = self.document_collector.collect(
                request.file_path,
                original_filename=request.original_filename,
            )

            processed_document = self.processing_service.process(
                capture_result.content
            )

            knowledge_source_data = KnowledgeSourceCreate(
                title=capture_result.title,
                source_type=request.source_type,
                raw_content=processed_document.cleaned_text,
            )

            knowledge_source = self.knowledge_source_service.create(
                self.db,
                knowledge_source_data,
            )

            db_chunks = self.text_chunk_service.create_chunks(
                self.db,
                knowledge_source.id,
                processed_document.chunks,
            )

            self.fact_persistence_service.persist_facts(
                db=self.db,
                knowledge_source_id=knowledge_source.id,
                facts=processed_document.facts,
                db_chunks=db_chunks,
            )

            resolved_entities = (
                self.entity_persistence_service.persist_entities(
                    self.db,
                    processed_document.chunks,
                    db_chunks,
                )
            )

            resolved_relationships = (
                self.relationship_persistence_service.persist_relationships(
                    self.db,
                    processed_document.relationships,
                    knowledge_source.id,
                    db_chunks,
                )
            )

            # Preserve collector metadata on the ingestion record.

            current_record = self.ingestion_service.get_record(
                self.db,
                ingestion_id,
            )

            current_record.source_metadata = {
                **(current_record.source_metadata or {}),
                **capture_result.metadata,
                "warnings": capture_result.warnings,
            }

            # Complete ingestion inside the same PostgreSQL transaction.

            self.ingestion_service.mark_completed_in_transaction(
                db=self.db,
                record_id=ingestion_id,
                knowledge_source_id=knowledge_source.id,
            )

            # Knowledge source and ingestion completion commit together.

            self.db.commit()
            self.db.refresh(knowledge_source)

        except Exception as exc:
            self.db.rollback()

            self._mark_ingestion_failed(
                ingestion_id,
                exc,
            )

            logger.exception(
                "Document ingestion failed. Ingestion ID: %s",
                ingestion_id,
            )

            raise

        # Step 4: Prepare Qdrant data using committed database IDs.

        qdrant_chunks = []

        for processed_chunk, db_chunk in zip(
            processed_document.chunks,
            db_chunks,
        ):
            qdrant_chunks.append(
                {
                    "chunk_id": db_chunk.id,
                    "knowledge_source_id": knowledge_source.id,
                    "chunk_index": processed_chunk.chunk_index,
                    "content": processed_chunk.content,
                    "embedding": processed_chunk.embedding,
                }
            )

        # Step 5: Synchronize external stores independently.

        self.ingestion_service.mark_sync_processing(
            self.db,
            ingestion_id,
        )

        try:
            self.qdrant_service.create_collection()

            self.qdrant_service.upsert_chunks(
                qdrant_chunks
            )

            self.graph_persistence_service.persist_entities(
                resolved_entities
            )

            self.graph_persistence_service.persist_relationships(
                resolved_relationships
            )

            self.ingestion_service.mark_sync_completed(
                self.db,
                ingestion_id,
            )

        except Exception as exc:
            self._mark_sync_failed(
                ingestion_id,
                exc,
            )

            logger.exception(
                "External synchronization failed for knowledge source %s.",
                knowledge_source.id,
            )

            raise RuntimeError(
                f"Document {knowledge_source.id} was saved in PostgreSQL, "
                "but Qdrant/Neo4j synchronization failed. "
                "The synchronization status has been recorded for retry."
            ) from exc

        return knowledge_source

    def capture_text(self, data: KnowledgeSourceCreate):
        """
        Process text knowledge through the existing document pipeline.
        The temporary file is always removed after processing.
        """
        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                suffix=".txt",
                delete=False,
            ) as temporary_file:
                temporary_file.write(data.raw_content)
                temporary_path = temporary_file.name

            request = CaptureDocumentRequest(
                file_path=temporary_path,
                original_filename=data.title,
                source_type=data.source_type,
                capture_method="text_submission",
            )

            return self.capture_document(request)

        finally:
            if temporary_path:
                Path(temporary_path).unlink(missing_ok=True)
    def retry_external_sync(self, ingestion_id: int):
        """
        Retry Qdrant and Neo4j synchronization using
        previously persisted PostgreSQL records.

        Does not repeat document extraction.
        """

        record = self.ingestion_service.get_record(
            self.db, ingestion_id
        )

        if record.status != "COMPLETED":
            raise ValueError(
                "Only completed ingestion records can be synchronized."
            )

        if record.sync_status == "COMPLETED":
            return record

        # Enforce synchronization retry limit.
        self.ingestion_service.mark_sync_processing(
            self.db, ingestion_id
        )

        try:
            source = self.db.get(
                KnowledgeSource,
                record.knowledge_source_id,
            )

            if source is None:
                raise ValueError("Knowledge source not found.")

            # Load previously persisted chunks.
            chunks = (
                self.db.query(TextChunk)
                .filter(
                    TextChunk.knowledge_source_id == source.id
                )
                .order_by(TextChunk.chunk_index)
                .all()
            )

            # Regenerate embeddings only.
            embedding_generator = LocalEmbeddingGenerator()

            embeddings = embedding_generator.generate(
                [chunk.content for chunk in chunks]
            )

            qdrant_chunks = [
                {
                    "chunk_id": chunk.id,
                    "knowledge_source_id": source.id,
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                    "embedding": embedding,
                }
                for chunk, embedding in zip(chunks, embeddings)
            ]

            # Load entities belonging to this source.
            entities = (
                self.db.query(Entity)
                .join(
                    EntityMention,
                    EntityMention.entity_id == Entity.id,
                )
                .join(
                    TextChunk,
                    TextChunk.id == EntityMention.text_chunk_id,
                )
                .filter(
                    TextChunk.knowledge_source_id == source.id
                )
                .distinct()
                .all()
            )

            # Load relationships supported by this source.
            relationships = (
                self.db.query(Relationship)
                .join(
                    RelationshipEvidence,
                    RelationshipEvidence.relationship_id
                    == Relationship.id,
                )
                .filter(
                    RelationshipEvidence.knowledge_source_id
                    == source.id
                )
                .distinct()
                .all()
            )

            # Retry Qdrant synchronization.
            self.qdrant_service.create_collection()
            self.qdrant_service.upsert_chunks(qdrant_chunks)

            # Retry Neo4j synchronization.
            self.graph_persistence_service.persist_entities(
                entities
            )

            self.graph_persistence_service.persist_relationships(
                relationships
            )

            # Mark synchronization successful.
            return self.ingestion_service.mark_sync_completed(
                self.db, ingestion_id
            )

        except Exception as exc:
            self.db.rollback()

            self._mark_sync_failed(ingestion_id, exc)

            logger.exception(
                "Synchronization retry failed for ingestion %s",
                ingestion_id,
            )

            raise RuntimeError(
                f"Synchronization retry failed: {exc}"
            ) from exc
