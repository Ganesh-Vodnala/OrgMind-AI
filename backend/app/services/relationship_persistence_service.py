
import hashlib

from sqlalchemy.orm import Session

from app.models.relationship import Relationship
from app.models.relationship_evidence import RelationshipEvidence
from app.models.text_chunk import TextChunk

from app.repositories.relationship_repository import (
    RelationshipRepository
)

from app.services.entity_resolution_service import (
    EntityResolutionService
)


class RelationshipPersistenceService:

    VALID_CLASSIFICATIONS = {
        "EXPLICIT",
        "INFERRED",
        "UNCERTAIN"
    }

    VALID_VERIFICATION_STATUSES = {
        "PENDING",
        "VERIFIED",
        "REJECTED"
    }

    @staticmethod
    def _normalize_evidence(evidence: str) -> str:
        return " ".join(evidence.split()).casefold()

    @staticmethod
    def _create_evidence_hash(evidence: str) -> str:
        normalized = (
            RelationshipPersistenceService._normalize_evidence(
                evidence
            )
        )

        return hashlib.sha256(
            normalized.encode("utf-8")
        ).hexdigest()

    @staticmethod
    def persist_relationships(
        db: Session,
        processing_relationships,
        knowledge_source_id: int,
        db_chunks: list[TextChunk]
    ) -> list[Relationship]:

        persisted_relationships = {}
        seen_evidence_keys = set()

        db_chunk_map = {
            chunk.chunk_index: chunk
            for chunk in db_chunks
        }

        for processing_relationship in processing_relationships:

            source_entity = processing_relationship.source_entity
            target_entity = processing_relationship.target_entity

            source_resolution = EntityResolutionService.resolve(
                db=db,
                name=source_entity.text,
                entity_type=source_entity.entity_type
            )

            target_resolution = EntityResolutionService.resolve(
                db=db,
                name=target_entity.text,
                entity_type=target_entity.entity_type
            )

            source_db_entity = source_resolution.entity
            target_db_entity = target_resolution.entity

            if source_db_entity is None or target_db_entity is None:
                continue

            relationship_type = (
                processing_relationship.relationship_type
                .strip()
                .upper()
            )

            confidence = processing_relationship.confidence

            if confidence is not None and not 0 <= confidence <= 1:
                raise ValueError(
                    "Relationship confidence must be between 0 and 1."
                )

            relationship = RelationshipRepository.create(
                db=db,
                source_entity_id=source_db_entity.id,
                target_entity_id=target_db_entity.id,
                relationship_type=relationship_type,
                confidence=confidence,
                evidence=processing_relationship.evidence
            )

            persisted_relationships[relationship.id] = relationship

            evidence = processing_relationship.evidence

            if not evidence or not evidence.strip():
                continue

            evidence = evidence.strip()

            evidence_hash = (
                RelationshipPersistenceService._create_evidence_hash(
                    evidence
                )
            )

            evidence_key = (
                relationship.id,
                knowledge_source_id,
                evidence_hash
            )

            if evidence_key in seen_evidence_keys:
                continue

            seen_evidence_keys.add(evidence_key)

            existing_evidence = (
                db.query(RelationshipEvidence.id)
                .filter(
                    RelationshipEvidence.relationship_id == relationship.id,
                    RelationshipEvidence.knowledge_source_id == knowledge_source_id,
                    RelationshipEvidence.evidence_hash == evidence_hash
                )
                .first()
            )

            if existing_evidence is not None:
                continue

            chunk_index = getattr(
                processing_relationship,
                "chunk_index",
                None
            )

            db_chunk = db_chunk_map.get(chunk_index)

            classification = (
                getattr(
                    processing_relationship,
                    "classification",
                    "EXPLICIT"
                ) or "EXPLICIT"
            ).strip().upper()

            verification_status = (
                getattr(
                    processing_relationship,
                    "verification_status",
                    "PENDING"
                ) or "PENDING"
            ).strip().upper()

            if classification not in RelationshipPersistenceService.VALID_CLASSIFICATIONS:
                raise ValueError(
                    f"Invalid relationship classification: {classification}"
                )

            if verification_status not in RelationshipPersistenceService.VALID_VERIFICATION_STATUSES:
                raise ValueError(
                    f"Invalid verification status: {verification_status}"
                )

            evidence_record = RelationshipEvidence(
                relationship_id=relationship.id,
                knowledge_source_id=knowledge_source_id,
                text_chunk_id=(
                    db_chunk.id if db_chunk is not None else None
                ),
                evidence=evidence,
                evidence_hash=evidence_hash,
                classification=classification,
                confidence=confidence,
                verification_status=verification_status
            )

            db.add(evidence_record)

        db.flush()

        return list(persisted_relationships.values())
