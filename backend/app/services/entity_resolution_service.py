
from sqlalchemy.orm import Session

from app.repositories.entity_repository import EntityRepository
from app.repositories.entity_alias_repository import EntityAliasRepository

from app.services.entity_normalization_service import (
    EntityNormalizationService,
)
from app.services.entity_type_normalization_service import (
    EntityTypeNormalizationService,
)
from app.services.entity_resolution_result import (
    EntityResolutionResult,
)
from app.services.ai_entity_resolution_service import (
    AIEntityResolutionService,
)
from app.services.entity_resolution_policy_service import (
    EntityResolutionPolicyService,
)

from app.engines.intelligence.providers.local_llm_provider import (
    LocalLLMProvider,
)


class EntityResolutionService:

    similarity_service = None
    ai_resolution_service = None

    @classmethod
    def initialize_services(cls):
        from app.services.entity_similarity_service import (
            EntitySimilarityService,
        )

        cls.similarity_service = EntitySimilarityService()

        cls.ai_resolution_service = AIEntityResolutionService(
            llm_provider=LocalLLMProvider()
        )

    @classmethod
    def resolve(
        cls,
        db: Session,
        name: str,
        entity_type: str,
        context: str = "",
    ) -> EntityResolutionResult:

        canonical_name = EntityNormalizationService.normalize(name)

        if not canonical_name:
            return EntityResolutionResult(
                entity=None,
                method="UNRESOLVED",
                candidates=[],
            )

        normalized_type = EntityTypeNormalizationService.normalize(
            entity_type
        )

        # 1. Exact entity match: canonical name + entity type.
        entity = EntityRepository.find_by_canonical_name(
            db,
            canonical_name,
            normalized_type,
        )

        if entity is not None:
            return EntityResolutionResult(
                entity=entity,
                method="EXACT",
                candidates=[],
            )

        # 2. Alias match restricted to the same entity type.
        alias = EntityAliasRepository.find_by_canonical_alias(
            db,
            canonical_name,
            normalized_type,
        )

        if alias is not None:
            return EntityResolutionResult(
                entity=alias.entity,
                method="ALIAS",
                candidates=[],
            )

        # Initialize expensive AI services only when needed.
        if cls.similarity_service is None or cls.ai_resolution_service is None:
            cls.initialize_services()

        # 3. Find semantically similar entities of the same type.
        candidates = cls.similarity_service.find_similar_entities(
            db=db,
            name=name,
            entity_type=normalized_type,
            limit=5,
            min_similarity=0.70,
        )

        if not candidates:
            return EntityResolutionResult(
                entity=None,
                method="UNRESOLVED",
                candidates=[],
            )

        candidate = candidates[0]

        # 4. Ask AI whether the candidate represents the same entity.
        ai_result = cls.ai_resolution_service.resolve(
            source_name=name,
            source_type=normalized_type,
            candidate_name=candidate["name"],
            candidate_type=candidate["entity_type"],
            context=context,
        )

        policy_decision = EntityResolutionPolicyService.apply(
            ai_result
        )

        # 5. Return the existing entity only when policy approves.
        if policy_decision == "MATCH":
            resolved_entity = EntityRepository.find_by_canonical_name(
                db,
                EntityNormalizationService.normalize(
                    candidate["name"]
                ),
                normalized_type,
            )

            if resolved_entity is not None:
                return EntityResolutionResult(
                    entity=resolved_entity,
                    method="AI_MATCH",
                    candidates=candidates,
                )

        return EntityResolutionResult(
            entity=None,
            method=policy_decision,
            candidates=candidates,
        )
