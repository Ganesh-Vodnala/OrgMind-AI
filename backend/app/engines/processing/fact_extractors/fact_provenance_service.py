
import re
from typing import List

from app.engines.processing.models.fact import Fact
from app.engines.processing.models.text_chunk import TextChunk


class FactProvenanceService:

    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalize whitespace and case for reliable evidence matching."""
        return re.sub(r"\s+", " ", text.strip()).casefold()

    @classmethod
    def assign_chunk_indices(
        cls,
        facts: List[Fact],
        chunks: List[TextChunk]
    ) -> List[Fact]:

        for fact in facts:
            fact.chunk_index = None

            if not fact.evidence or not fact.evidence.strip():
                continue

            normalized_evidence = cls.normalize_text(fact.evidence)

            for chunk in chunks:
                normalized_chunk = cls.normalize_text(chunk.content)

                if normalized_evidence in normalized_chunk:
                    fact.chunk_index = chunk.chunk_index
                    break

        return facts
