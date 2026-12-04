import json
from typing import List

from app.engines.processing.models.entity import Entity
from app.engines.processing.models.relationship import Relationship

from app.engines.processing.relationship_extractors.base.base_relationship_extractor import (
    BaseRelationshipExtractor
)

from app.engines.intelligence.base.base_llm_provider import (
    BaseLLMProvider
)


class AIRelationshipExtractor(BaseRelationshipExtractor):

    def __init__(self, llm_provider: BaseLLMProvider):
        self.llm_provider = llm_provider

    def extract(
        self,
        text: str,
        entities: List[Entity]
    ) -> List[Relationship]:

        if not text or not text.strip():
            return []

        if not entities:
            return []

        entity_names = [
            entity.text
            for entity in entities
        ]

        prompt = f"""
You are a relationship extraction system for an organizational
knowledge platform.

Identify meaningful relationships between the entities explicitly
present in the text.

Known entities:
{json.dumps(entity_names, indent=2)}

Return ONLY valid JSON.

Use exactly this format:

{{
    "relationships": [
        {{
            "source_entity": "entity name",
            "target_entity": "entity name",
            "relationship_type": "RELATIONSHIP_TYPE",
            "evidence": "supporting sentence from the text"
        }}
    ]
}}

Rules:
1. Use ONLY entities from the provided known entity list.
2. Do not invent entities.
3. Only extract relationships explicitly supported by the text.
4. Preserve entity names exactly as provided.
5. Use concise relationship types such as:
   USES
   BUYS
   BOUGHT
   PROVIDES
   EXPLAINS
   DEVELOPS
   DEPENDS_ON
   CREATED
   DESIGNED
   OWNS
   MAINTAINS
   WORKS_ON
   LEADS
   MANAGES
   CONTRIBUTES_TO
   DEPLOYED_ON
6. Do not infer relationships that are not supported by the text.
7. Evidence must be a sentence or phrase from the input text.
8. Do not include explanations outside the JSON.

Text:
{text}
"""

        response = self.llm_provider.generate(
            prompt,
            response_format="json"
        )
        try:
            data = json.loads(response)
        except json.JSONDecodeError:
            return []

        if isinstance(data, dict):
            extracted_items = data.get(
                "relationships",
                []
            )

        elif isinstance(data, list):
            extracted_items = data

        else:
            return []

        entity_map = {
            entity.text.lower(): entity
            for entity in entities
        }

        relationships = []

        for item in extracted_items:

            if not isinstance(item, dict):
                continue

            source_name = item.get(
                "source_entity"
            )

            target_name = item.get(
                "target_entity"
            )

            relationship_type = item.get(
                "relationship_type"
            )

            evidence = item.get(
                "evidence"
            )

            if (
                not source_name
                or not target_name
                or not relationship_type
            ):
                continue

            source_entity = entity_map.get(
                source_name.lower()
            )

            target_entity = entity_map.get(
                target_name.lower()
            )

            if source_entity is None:
                continue

            if target_entity is None:
                continue

            relationships.append(
                Relationship(
                    source_entity=source_entity,
                    target_entity=target_entity,
                    relationship_type=relationship_type.strip().upper(),
                    evidence=evidence
                )
            )

        return relationships
