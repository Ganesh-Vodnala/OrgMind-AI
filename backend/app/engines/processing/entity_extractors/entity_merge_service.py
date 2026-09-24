from typing import List

from app.engines.processing.models.entity import Entity
from app.services.entity_normalization_service import (
    EntityNormalizationService
)


class EntityMergeService:

    @staticmethod
    def merge(
        entities: List[Entity]
    ) -> List[Entity]:

        merged_entities = []
        seen = set()

        for entity in entities:

            canonical_name = (
                EntityNormalizationService.normalize(
                    entity.text
                )
            )

            if not canonical_name:
                continue

            key = (
                canonical_name,
                entity.entity_type
            )

            if key in seen:
                continue

            seen.add(key)
            merged_entities.append(entity)

        return merged_entities