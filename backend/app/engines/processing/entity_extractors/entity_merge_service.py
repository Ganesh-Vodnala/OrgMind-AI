
from typing import List

from app.engines.processing.models.entity import Entity
from app.services.entity_normalization_service import (
    EntityNormalizationService
)
from app.services.entity_type_normalization_service import (
    EntityTypeNormalizationService
)


class EntityMergeService:

    @staticmethod
    def merge(entities: List[Entity]) -> List[Entity]:

        merged_entities = []
        entity_index = {}

        for entity in entities:

            canonical_name = EntityNormalizationService.normalize(
                entity.text
            )

            if not canonical_name:
                continue

            entity_type = EntityTypeNormalizationService.normalize(
                entity.entity_type
            )

            # Same name and same position means duplicate extraction.
            key = (
                canonical_name,
                entity.start_offset,
                entity.end_offset
            )

            if key in entity_index:

                position = entity_index[key]
                existing = merged_entities[position]

                # Prefer a specific type over generic CONCEPT.
                if (
                    existing.entity_type == "CONCEPT"
                    and entity_type != "CONCEPT"
                ):
                    merged_entities[position] = Entity(
                        text=entity.text,
                        entity_type=entity_type,
                        start_offset=entity.start_offset,
                        end_offset=entity.end_offset,
                        confidence=entity.confidence
                    )

                continue

            normalized_entity = Entity(
                text=entity.text,
                entity_type=entity_type,
                start_offset=entity.start_offset,
                end_offset=entity.end_offset,
                confidence=entity.confidence
            )

            entity_index[key] = len(merged_entities)
            merged_entities.append(normalized_entity)

        return merged_entities
