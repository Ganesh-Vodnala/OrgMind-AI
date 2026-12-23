
import json
import re
from typing import List, Optional, Tuple

from app.engines.processing.models.entity import Entity
from app.engines.processing.models.relationship import Relationship
from app.engines.processing.relationship_extractors.base.base_relationship_extractor import (
    BaseRelationshipExtractor
)
from app.engines.intelligence.base.base_llm_provider import (
    BaseLLMProvider
)


class AIRelationshipExtractor(BaseRelationshipExtractor):

    ALLOWED_CLASSIFICATIONS = {
        "EXPLICIT",
        "INFERRED",
        "UNCERTAIN"
    }

    ALLOWED_RELATIONSHIP_TYPES = {
        "USES", "USED_BY", "BUYS", "BOUGHT", "PROVIDES",
        "EXPLAINS", "DEVELOPS", "DEPENDS_ON", "CREATED",
        "DESIGNED", "OWNS", "MAINTAINS", "WORKS_ON",
        "WORKS_WITH", "LEADS", "MANAGES", "CONTRIBUTES_TO",
        "DEPLOYED_ON", "REPORTS_TO", "PART_OF", "LOCATED_IN",
        "SUPPORTS", "SUPPORTED_BY", "COLLABORATES_WITH"
    }

    def __init__(self, llm_provider: BaseLLMProvider):
        self.llm_provider = llm_provider

    @staticmethod
    def normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text.strip()).casefold()

    @classmethod
    def contains_entity(cls, evidence: str, entity_name: str) -> bool:
        normalized_evidence = cls.normalize(evidence)
        normalized_name = cls.normalize(entity_name)

        if not normalized_name:
            return False

        pattern = (
            r"(?<!\w)"
            + re.escape(normalized_name)
            + r"(?!\w)"
        )

        return re.search(pattern, normalized_evidence) is not None

    @staticmethod
    def normalize_confidence(value) -> Optional[float]:
        if value is None:
            return None

        try:
            confidence = float(value)
        except (TypeError, ValueError):
            return None

        return max(0.0, min(1.0, confidence))

    @staticmethod
    def find_evidence_span(
        text: str,
        evidence: str
    ) -> Optional[Tuple[int, int]]:
        """
        Find evidence in the original document while allowing
        whitespace differences.
        """

        parts = evidence.strip().split()

        if not parts:
            return None

        pattern = r"\s+".join(re.escape(part) for part in parts)

        match = re.search(pattern, text, flags=re.IGNORECASE)

        if match is None:
            return None

        return match.start(), match.end()

    @classmethod
    def find_entity_occurrence(
        cls,
        entities: List[Entity],
        entity_name: str,
        evidence_start: int,
        evidence_end: int
    ) -> Optional[Entity]:
        """
        Select an entity mention that belongs to the evidence span.

        If multiple matching mentions occur in the same evidence,
        reject the ambiguous result rather than guessing.
        """

        normalized_name = cls.normalize(entity_name)

        candidates = [
            entity
            for entity in entities
            if cls.normalize(entity.text) == normalized_name
            and entity.start_offset >= evidence_start
            and entity.end_offset <= evidence_end
        ]

        if len(candidates) != 1:
            return None

        return candidates[0]

    def extract(
        self,
        text: str,
        entities: List[Entity]
    ) -> List[Relationship]:

        if not text or not text.strip() or not entities:
            return []

        entity_names = list(dict.fromkeys(
            entity.text for entity in entities
        ))

        prompt = f"""
You are an organizational knowledge relationship extraction system.

Identify useful relationships between the known entities.

KNOWN ENTITIES:
{json.dumps(entity_names, indent=2)}

Return ONLY valid JSON:

{{
    "relationships": [
        {{
            "source_entity": "exact known entity name",
            "target_entity": "exact known entity name",
            "relationship_type": "RELATIONSHIP_TYPE",
            "classification": "EXPLICIT",
            "confidence": 0.95,
            "evidence": "exact supporting passage from the document"
        }}
    ]
}}

CLASSIFICATION RULES:

1. EXPLICIT:
   The document directly states the relationship.

2. INFERRED:
   The relationship is reasonably supported by surrounding context,
   even if the exact relationship is not directly stated.

3. UNCERTAIN:
   There is a potentially useful connection, but the evidence
   is insufficient to establish it confidently.
   Do not present it as an established fact.

EXTRACTION RULES:

1. Use only names from the known entity list.
2. Preserve entity names exactly.
3. Preserve the direction of every relationship correctly.
4. Use only the allowed relationship types:
   USES, USED_BY, BUYS, BOUGHT, PROVIDES, EXPLAINS,
   DEVELOPS, DEPENDS_ON, CREATED, DESIGNED, OWNS,
   MAINTAINS, WORKS_ON, WORKS_WITH, LEADS, MANAGES,
   CONTRIBUTES_TO, DEPLOYED_ON, REPORTS_TO, PART_OF,
   LOCATED_IN, SUPPORTS, SUPPORTED_BY, COLLABORATES_WITH.
5. Evidence must be copied verbatim from the document.
6. Evidence must contain both the source and target entity names.
7. Never invent entities or relationships.
8. Never assume relationships based only on proximity.
9. Assign confidence between 0.0 and 1.0 based on evidence.
10. Confidence is not proof of a relationship.
11. Do not use general world knowledge as evidence.
12. Do not return duplicate relationships with identical evidence.
13. Return an empty relationships array when no relationship is supported.
14. Return valid JSON only. No explanations outside JSON.
DOCUMENT:
{text}
"""

        response = self.llm_provider.generate(
            prompt,
            response_format="json"
        )

        try:
            data = json.loads(response)
        except (json.JSONDecodeError, TypeError):
            return []

        if isinstance(data, dict):
            extracted_items = data.get("relationships", [])
        elif isinstance(data, list):
            extracted_items = data
        else:
            return []

        relationships = []

        for item in extracted_items:

            if not isinstance(item, dict):
                continue

            source_name = item.get("source_entity")
            target_name = item.get("target_entity")
            relationship_type = item.get("relationship_type")
            evidence = item.get("evidence")

            if not all(
                isinstance(value, str) and value.strip()
                for value in (
                    source_name,
                    target_name,
                    relationship_type,
                    evidence
                )
            ):
                continue

            relationship_type = relationship_type.strip().upper()

            if relationship_type not in self.ALLOWED_RELATIONSHIP_TYPES:
                continue

            evidence = evidence.strip()

            evidence_span = self.find_evidence_span(text, evidence)

            if evidence_span is None:
                continue

            evidence_start, evidence_end = evidence_span

            source_entity = self.find_entity_occurrence(
                entities,
                source_name,
                evidence_start,
                evidence_end
            )

            target_entity = self.find_entity_occurrence(
                entities,
                target_name,
                evidence_start,
                evidence_end
            )

            if source_entity is None or target_entity is None:
                continue

            if source_entity is target_entity:
                continue

            if not self.contains_entity(evidence, source_entity.text):
                continue

            if not self.contains_entity(evidence, target_entity.text):
                continue

            classification = str(
                item.get("classification", "UNCERTAIN")
            ).strip().upper()

            if classification not in self.ALLOWED_CLASSIFICATIONS:
                classification = "UNCERTAIN"

            confidence = self.normalize_confidence(
                item.get("confidence")
            )

            relationships.append(
                Relationship(
                    source_entity=source_entity,
                    target_entity=target_entity,
                    relationship_type=relationship_type,
                    confidence=confidence,
                    evidence=evidence,
                    classification=classification,
                    verification_status="PENDING"
                )
            )

        return relationships
