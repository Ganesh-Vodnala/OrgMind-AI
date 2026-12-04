from sqlalchemy.orm import Session

from app.models.fact import Fact


class FactRepository:

    @staticmethod
    def create(
        db: Session,
        knowledge_source_id: int,
        text_chunk_id: int | None,
        fact_text: str,
        confidence: float | None = None,
        evidence: str | None = None
    ) -> Fact:

        fact = Fact(
            knowledge_source_id=knowledge_source_id,
            text_chunk_id=text_chunk_id,
            fact_text=fact_text,
            confidence=confidence,
            evidence=evidence
        )

        db.add(fact)
        db.commit()
        db.refresh(fact)

        return fact

    @staticmethod
    def get_by_source(
        db: Session,
        knowledge_source_id: int
    ) -> list[Fact]:

        return (
            db.query(Fact)
            .filter(
                Fact.knowledge_source_id == knowledge_source_id
            )
            .all()
        )