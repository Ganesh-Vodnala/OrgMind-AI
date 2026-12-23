
import json
import re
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

    @staticmethod
    def _parse_response(response: str) -> List[dict]:
        """
        Parse the LLM response.

        If the outer JSON is malformed, recover individually
        valid entity objects without accepting malformed objects.
        """

        if not isinstance(response, str) or not response.strip():
            return []

        try:
            data = json.loads(response)

            if isinstance(data, dict):
                items = data.get("entities", [])
            elif isinstance(data, list):
                items = data
            else:
                return []

            if not isinstance(items, list):
                return []

            return [
                item for item in items
                if isinstance(item, dict)
            ]

        except (json.JSONDecodeError, TypeError):
            pass

        # Recovery: locate complete JSON objects in a malformed response.
        decoder = json.JSONDecoder()
        recovered = []

        for index, character in enumerate(response):
            if character != "{":
                continue

            try:
                item, _ = decoder.raw_decode(response, index)
            except json.JSONDecodeError:
                continue

            if (
                isinstance(item, dict)
                and isinstance(item.get("text"), str)
                and isinstance(item.get("entity_type"), str)
            ):
                recovered.append(item)

        return recovered

    def extract(self, text: str) -> List[Entity]:

        if not text or not text.strip():
            return []

        prompt = f"""
You are an expert entity extraction system for an
organizational knowledge intelligence platform.

Extract ALL meaningful entities explicitly mentioned in the
document.

Consider these categories carefully:

1. PERSON: employee names and other people.
2. ORGANIZATION: companies and institutions.
3. PROJECT: internal and external projects.
4. PRODUCT: named products and platforms.
5. TECHNOLOGY: programming languages, frameworks, databases,
   cloud platforms, tools and infrastructure technologies.
6. TEAM: engineering teams, departments and other teams.
7. SYSTEM: applications, services and software systems.
8. SERVICE: named technical or business services.
9. DOCUMENT: named documents and reports.
10. LOCATION: explicitly named locations.
11. CONCEPT: meaningful organizational and technical concepts.

Return each distinct entity name only once.

IMPORTANT RULES:

- Do not overlook people or teams.
- Extract complete technology names, including multi-word names.
  Example: GitHub Actions, not just GitHub.
- Extract named monitoring and infrastructure tools.
- Preserve the exact entity name appearing in the document.
- Do not invent entities or expand abbreviations without evidence.
- Avoid ordinary words that do not identify meaningful entities.
- Select the most specific appropriate entity type.
- Do not return relationships or descriptions.
- Return valid JSON only.
- Do not include Markdown or explanations.

Required JSON structure:

{{
    "entities": [
        {{
            "text": "Maya Chen",
            "entity_type": "PERSON"
        }},
        {{
            "text": "GitHub Actions",
            "entity_type": "TECHNOLOGY"
        }}
    ]
}}

DOCUMENT:
{text}
"""

        response = self.llm_provider.generate(
            prompt,
            response_format="json"
        )

        extracted_items = self._parse_response(response)

        entities = []

        for item in extracted_items:

            entity_text = item.get("text")
            entity_type = item.get("entity_type")

            if (
                not isinstance(entity_text, str)
                or not entity_text.strip()
            ):
                continue

            if (
                not isinstance(entity_type, str)
                or not entity_type.strip()
            ):
                continue

            entity_text = entity_text.strip()

            normalized_entity_type = (
                EntityTypeNormalizationService.normalize(
                    entity_type
                )
            )

            pattern = re.compile(
                rf"(?<!\w){re.escape(entity_text)}(?!\w)",
                re.IGNORECASE
            )

            for match in pattern.finditer(text):

                entities.append(
                    Entity(
                        text=match.group(),
                        entity_type=normalized_entity_type,
                        start_offset=match.start(),
                        end_offset=match.end()
                    )
                )

        return entities
