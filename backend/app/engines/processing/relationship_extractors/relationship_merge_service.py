from typing import List

from app.engines.processing.models.relationship import Relationship
from app.services.entity_normalization_service import (
    EntityNormalizationService
)


class RelationshipMergeService:

    @staticmethod
    def merge(
        relationships: List[Relationship]
    ) -> List[Relationship]:

        merged_relationships = []
        seen = set()

        for relationship in relationships:

            source_name = EntityNormalizationService.normalize(
                relationship.source_entity.text
            )

            target_name = EntityNormalizationService.normalize(
                relationship.target_entity.text
            )

            relationship_type = (
                relationship.relationship_type.strip().upper()
            )

            evidence = (
                EntityNormalizationService.normalize(
                    relationship.evidence
                )
                if relationship.evidence
                else ""
            )

            classification = (
                relationship.classification.strip().upper()
            )

            if not source_name or not target_name:
                continue

            key = (
                source_name,
                relationship_type,
                target_name,
                evidence,
                classification
            )

            if key in seen:
                continue

            seen.add(key)
            merged_relationships.append(relationship)

        return merged_relationships
