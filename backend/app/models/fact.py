from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Fact(Base):
    __tablename__ = "facts"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    knowledge_source_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_sources.id"),
        nullable=False,
        index=True
    )

    text_chunk_id: Mapped[int | None] = mapped_column(
        ForeignKey("text_chunks.id"),
        nullable=True,
        index=True
    )

    fact_text: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    evidence: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    knowledge_source = relationship(
        "KnowledgeSource"
    )

    text_chunk = relationship(
        "TextChunk"
    )