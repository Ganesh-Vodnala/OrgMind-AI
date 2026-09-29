from app.services.ai_entity_resolution_result import (
    AIEntityResolutionResult
)


class EntityResolutionPolicyService:

    AI_MATCH_CONFIDENCE_THRESHOLD = 0.90

    @classmethod
    def apply(
        cls,
        result: AIEntityResolutionResult
    ) -> str:

        if result.decision == "MATCH":

            if (
                result.confidence
                >= cls.AI_MATCH_CONFIDENCE_THRESHOLD
            ):
                return "MATCH"

            return "UNCERTAIN"

        if result.decision == "NO_MATCH":
            return "NO_MATCH"

        return "UNCERTAIN"