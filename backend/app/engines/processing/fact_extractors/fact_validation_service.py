import re
from typing import List

from app.engines.processing.models.fact import Fact
from app.engines.processing.fact_extractors.fact_validation_result import (
    FactValidationResult,
    RejectedFact
)


class FactValidationService:

    @staticmethod
    def normalize_text(text: str) -> str:
        return re.sub(r"\s+", " ", text.strip())

    @classmethod
    def validate(
        cls,
        facts: List[Fact],
        source_text: str
    ) -> FactValidationResult:

        if not source_text or not source_text.strip():
            return FactValidationResult(
                valid_facts=[],
                rejected_facts=[]
            )

        normalized_source = cls.normalize_text(source_text)

        valid_facts = []
        rejected_facts = []
        seen = set()

        for fact in facts:

            if not fact.text or not fact.text.strip():
                rejected_facts.append(
                    RejectedFact(
                        fact=fact,
                        reason="Fact text is empty."
                    )
                )
                continue

            if not fact.evidence or not fact.evidence.strip():
                rejected_facts.append(
                    RejectedFact(
                        fact=fact,
                        reason="Evidence is missing."
                    )
                )
                continue

            normalized_fact = cls.normalize_text(fact.text)
            normalized_evidence = cls.normalize_text(fact.evidence)

            if normalized_evidence not in normalized_source:
                rejected_facts.append(
                    RejectedFact(
                        fact=fact,
                        reason="Evidence was not found in source text."
                    )
                )
                continue

            confidence = fact.confidence

            if confidence is not None:
                confidence = max(0.0, min(1.0, confidence))

            key = normalized_fact.lower()

            if key in seen:
                rejected_facts.append(
                    RejectedFact(
                        fact=fact,
                        reason="Duplicate fact."
                    )
                )
                continue

            seen.add(key)

            valid_facts.append(
                Fact(
                    text=normalized_fact,
                    confidence=confidence,
                    evidence=normalized_evidence
                )
            )

        return FactValidationResult(
            valid_facts=valid_facts,
            rejected_facts=rejected_facts
        )