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

Extract meaningful entities from the text, including people, organizations,
projects, products, applications, services, systems, technologies,
documents, and concepts when they are explicitly mentioned.

Entity types may include:
Entity types may include:
- PERSON — named or explicitly referenced people involved in the text
- ORGANIZATION — companies, institutions, or organizations
- PROJECT — projects or initiatives
- TECHNOLOGY — technologies, frameworks, languages, platforms, etc.
- PRODUCT — physical or software products/applications
- TEAM — teams or groups
- SYSTEM — systems or services
- DOCUMENT — documents or files
- LOCATION — places
- CONCEPT — ideas, concepts, or domains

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
4. Do not extract isolated ordinary words as entities, but extract concrete products, applications, services, systems, and technologies when they are explicitly mentioned and meaningful in the text.
5. Do not include explanations outside the JSON.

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
