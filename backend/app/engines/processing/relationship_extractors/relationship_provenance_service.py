import re
from typing import List, Optional

from app.engines.processing.models.relationship import Relationship
from app.engines.processing.models.text_chunk import TextChunk


class RelationshipProvenanceService:

    @staticmethod
    def normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text.strip()).casefold()

    @classmethod
    def find_chunk_index(
        cls,
        evidence: str,
        chunks: List[TextChunk]
    ) -> Optional[int]:

        normalized_evidence = cls.normalize(evidence)

        if not normalized_evidence:
            return None

        for chunk in chunks:

            normalized_content = cls.normalize(chunk.content)

            if normalized_evidence in normalized_content:
                return chunk.chunk_index

        return None

    @classmethod
    def assign_chunk_indices(
        cls,
        relationships: List[Relationship],
        chunks: List[TextChunk]
    ) -> List[Relationship]:

        for relationship in relationships:

            if not relationship.evidence:
                relationship.chunk_index = None
                continue

            relationship.chunk_index = cls.find_chunk_index(
                relationship.evidence,
                chunks
            )

        return relationships
