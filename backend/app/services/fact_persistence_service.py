
from sqlalchemy.orm import Session

from app.engines.processing.models.fact import Fact as ProcessingFact
from app.models.text_chunk import TextChunk
from app.repositories.fact_repository import FactRepository


class FactPersistenceService:

    @staticmethod
    def persist_facts(
        db: Session,
        knowledge_source_id: int,
        facts: list[ProcessingFact],
        db_chunks: list[TextChunk]
    ):

        db_chunk_map = {
            chunk.chunk_index: chunk
            for chunk in db_chunks
        }

        persisted_facts = []

        for fact in facts:

            if fact.chunk_index is None:
                raise ValueError(
                    f"Fact has no chunk provenance: {fact.text}"
                )

            db_chunk = db_chunk_map.get(fact.chunk_index)

            if db_chunk is None:
                raise ValueError(
                    f"No persisted chunk found for fact chunk_index "
                    f"{fact.chunk_index}: {fact.text}"
                )

            persisted_fact = FactRepository.create(
                db=db,
                knowledge_source_id=knowledge_source_id,
                text_chunk_id=db_chunk.id,
                fact_text=fact.text,
                confidence=fact.confidence,
                evidence=fact.evidence
            )

            persisted_facts.append(persisted_fact)

        return persisted_facts
