import json
from typing import List

from app.engines.processing.entity_extractors.base.base_entity_extractor import (
    BaseEntityExtractor
)
from app.engines.processing.models.entity import Entity
from app.engines.intelligence.base.base_llm_provider import (
    BaseLLMProvider
)
from app.services.entity_type_normalization_service import (
    EntityTypeNormalizationService
)


class AIEntityExtractor(BaseEntityExtractor):

    def __init__(self, llm_provider: BaseLLMProvider):
        self.llm_provider = llm_provider

    def extract(self, text: str) -> List[Entity]:

        if not text or not text.strip():
            return []

        prompt = f"""
You are an entity extraction system for an organizational knowledge platform.

Extract meaningful organizational entities from the text.

Entity types may include:
- PERSON
- ORGANIZATION
- PROJECT
- TECHNOLOGY
- PRODUCT
- TEAM
- SYSTEM
- DOCUMENT
- LOCATION
- CONCEPT

Return ONLY valid JSON.

Use exactly this format:

{{
    "entities": [
        {{
            "text": "entity name",
            "entity_type": "ENTITY_TYPE"
        }}
    ]
}}

Rules:
1. Extract entities explicitly supported by the text.
2. Do not invent entities.
3. Preserve the entity name as it appears in the text.
4. Do not extract ordinary words as entities.
5. Do not include explanations outside the JSON.

Text:
{text}
"""

        response = self.llm_provider.generate(prompt)

        try:
            data = json.loads(response)
        except json.JSONDecodeError:
            return []

        if isinstance(data, dict):
            extracted_items = data.get("entities", [])

        elif isinstance(data, list):
            extracted_items = data

        else:
            return []

        entities = []

        for item in extracted_items:

            if not isinstance(item, dict):
                continue

            entity_text = item.get("text")
            entity_type = item.get("entity_type")

            if not entity_text or not entity_type:
                continue

            start_offset = text.find(entity_text)

            if start_offset == -1:
                continue

            end_offset = start_offset + len(entity_text)

            normalized_entity_type = (
                EntityTypeNormalizationService.normalize(
                    entity_type
                )
            )

            entities.append(
                Entity(
                    text=entity_text,
                    entity_type=normalized_entity_type,
                    start_offset=start_offset,
                    end_offset=end_offset
                )
            )

        return entities
