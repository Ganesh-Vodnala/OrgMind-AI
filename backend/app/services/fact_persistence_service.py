from sqlalchemy.orm import Session

from app.engines.processing.models.fact import Fact as ProcessingFact
from app.repositories.fact_repository import FactRepository


class FactPersistenceService:

    def persist_facts(
        self,
        db: Session,
        knowledge_source_id: int,
        text_chunk_id: int | None,
        facts: list[ProcessingFact]
    ):

        persisted_facts = []

        for fact in facts:

            persisted_fact = FactRepository.create(
                db=db,
                knowledge_source_id=knowledge_source_id,
                text_chunk_id=text_chunk_id,
                fact_text=fact.text,
                confidence=fact.confidence,
                evidence=fact.evidence
            )

            persisted_facts.append(persisted_fact)

        return persisted_facts