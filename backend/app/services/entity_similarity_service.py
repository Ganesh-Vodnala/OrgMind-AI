from typing import List, Dict, Any

from sentence_transformers import SentenceTransformer

from app.models.entity import Entity
from app.repositories.entity_repository import EntityRepository
from app.services.entity_normalization_service import (
    EntityNormalizationService
)


class EntitySimilarityService:

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2"
    ):
        self.model = SentenceTransformer(model_name)

    def find_similar_entities(
        self,
        db,
        name: str,
        entity_type: str,
        limit: int = 5,
        min_similarity: float = 0.70
    ) -> List[Dict[str, Any]]:

        if not name or not name.strip():
            return []

        normalized_name = (
            EntityNormalizationService.normalize(name)
        )

        if not normalized_name:
            return []

        existing_entities = (
            EntityRepository.find_by_entity_type(
                db,
                entity_type
            )
        )

        if not existing_entities:
            return []

        candidate_names = [
            EntityNormalizationService.normalize(
                entity.name
            )
            for entity in existing_entities
        ]

        query_embedding = self.model.encode(
            [normalized_name],
            normalize_embeddings=True
        )

        candidate_embeddings = self.model.encode(
            candidate_names,
            normalize_embeddings=True
        )

        similarities = (
            query_embedding @ candidate_embeddings.T
        )[0]

        candidates = []

        for entity, similarity in zip(
            existing_entities,
            similarities
        ):

            score = float(similarity)

            if score < min_similarity:
                continue

            candidates.append(
                {
                    "entity_id": entity.id,
                    "name": entity.name,
                    "entity_type": entity.entity_type,
                    "similarity": score
                }
            )

        candidates.sort(
            key=lambda item: item["similarity"],
            reverse=True
        )

        return candidates[:limit]