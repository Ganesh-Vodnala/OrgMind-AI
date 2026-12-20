from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class RelationshipEvidence(Base):
    __tablename__ = "relationship_evidence"

    __table_args__ = (
        UniqueConstraint(
            "relationship_id",
            "knowledge_source_id",
            "evidence_hash",
            name="uq_relationship_evidence_source_hash",
        ),
        CheckConstraint(
            "classification IN ('EXPLICIT', 'INFERRED', 'UNCERTAIN')",
            name="ck_relationship_evidence_classification",
        ),
        CheckConstraint(
            "verification_status IN ('PENDING', 'VERIFIED', 'REJECTED')",
            name="ck_relationship_evidence_verification_status",
        ),
        CheckConstraint(
            "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)",
            name="ck_relationship_evidence_confidence",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    relationship_id: Mapped[int] = mapped_column(
        ForeignKey("relationships.id"),
        nullable=False,
        index=True,
    )

    knowledge_source_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_sources.id"),
        nullable=False,
        index=True,
    )

    text_chunk_id: Mapped[int | None] = mapped_column(
        ForeignKey("text_chunks.id"),
        nullable=True,
        index=True,
    )

    evidence: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    evidence_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    classification: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="EXPLICIT",
    )

    confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    verification_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )

    canonical_relationship = relationship("Relationship")
    knowledge_source = relationship("KnowledgeSource")
    text_chunk = relationship("TextChunk")
