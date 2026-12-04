from typing import List

from app.engines.processing.models.fact import Fact
from app.engines.processing.models.text_chunk import TextChunk


class FactProvenanceService:

    @staticmethod
    def assign_chunk_indices(
        facts: List[Fact],
        chunks: List[TextChunk]
    ) -> List[Fact]:

        for fact in facts:

            if not fact.evidence:
                continue

            normalized_evidence = fact.evidence.strip()

            for chunk in chunks:

                if normalized_evidence in chunk.content:
                    fact.chunk_index = chunk.chunk_index
                    break

        return facts