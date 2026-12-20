import json
import re
from typing import List, Optional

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
        "USES",
        "USED_BY",
        "BUYS",
        "BOUGHT",
        "PROVIDES",
        "EXPLAINS",
        "DEVELOPS",
        "DEPENDS_ON",
        "CREATED",
        "DESIGNED",
        "OWNS",
        "MAINTAINS",
        "WORKS_ON",
        "WORKS_WITH",
        "LEADS",
        "MANAGES",
        "CONTRIBUTES_TO",
        "DEPLOYED_ON",
        "REPORTS_TO",
        "PART_OF",
        "LOCATED_IN",
        "SUPPORTS",
        "SUPPORTED_BY",
        "COLLABORATES_WITH"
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

Your task is to identify useful relationships between known entities
in the supplied company document.

KNOWN ENTITIES:
{json.dumps(entity_names, indent=2)}

Return ONLY valid JSON in this exact structure:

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
   The relationship is reasonably supported by the surrounding context,
   even if the exact relationship is not stated using those words.

3. UNCERTAIN:
   There is a potentially useful connection, but the available evidence
   is insufficient to establish it confidently. Do not present it as fact.

EXTRACTION RULES:

1. Use only entities from the known entity list.
2. Preserve entity names exactly as provided.
3. Never invent entities, technologies, activities or relationships.
4. Preserve the direction of every relationship correctly.
5. Use concise uppercase relationship types.
6. Use only these relationship types:
   USES, USED_BY, BUYS, BOUGHT, PROVIDES, EXPLAINS,
   DEVELOPS, DEPENDS_ON, CREATED, DESIGNED, OWNS,
   MAINTAINS, WORKS_ON, WORKS_WITH, LEADS, MANAGES,
   CONTRIBUTES_TO, DEPLOYED_ON, REPORTS_TO, PART_OF,
   LOCATED_IN, SUPPORTS, SUPPORTED_BY, COLLABORATES_WITH.
7. Evidence must be copied verbatim from the document.
8. Evidence must contain both the source and target entity names.
9. For inferred relationships, provide the actual contextual passage
   that supports the inference.
10. Never assume that a person manages, owns, deploys or develops
    something merely because their name appears near it.
11. Assign confidence between 0.0 and 1.0 based on the available
    evidence. Do not treat confidence as proof.
12. Do not create relationships based only on general world knowledge.
13. Do not return duplicate relationships with identical evidence.
14. Return an empty relationships array when no useful relationship
    can be supported.
15. Return valid JSON only. No explanations outside JSON.

IMPORTANT EXAMPLE:

Text:
"Bob manages the cloud infrastructure using Neo4j."

Reasonable extraction:
- Bob -> MANAGES -> cloud infrastructure, if both are known entities.
- Bob -> USES -> Neo4j, classification INFERRED.

Do NOT extract:
- Bob -> DEPLOYED_ON -> Neo4j.

The text does not establish that deployment relationship.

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

        entity_map = {
            entity.text.casefold(): entity
            for entity in entities
        }

        relationships = []
        source_text_normalized = self.normalize(text)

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

            source_entity = entity_map.get(source_name.casefold())
            target_entity = entity_map.get(target_name.casefold())

            if source_entity is None or target_entity is None:
                continue

            if source_entity is target_entity:
                continue

            relationship_type = relationship_type.strip().upper()

            if relationship_type not in self.ALLOWED_RELATIONSHIP_TYPES:
                continue

            normalized_evidence = self.normalize(evidence)

            if normalized_evidence not in source_text_normalized:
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
                    evidence=evidence.strip(),
                    classification=classification,
                    verification_status="PENDING"
                )
            )

        return relationships
