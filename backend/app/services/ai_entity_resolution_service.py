
import json
import math

from app.engines.intelligence.base.base_llm_provider import (
    BaseLLMProvider
)
from app.services.ai_entity_resolution_result import (
    AIEntityResolutionResult
)


class AIEntityResolutionService:

    def __init__(self, llm_provider: BaseLLMProvider):
        self.llm_provider = llm_provider

    def resolve(
        self,
        source_name: str,
        source_type: str,
        candidate_name: str,
        candidate_type: str,
        context: str
    ) -> AIEntityResolutionResult:

        prompt = f"""
You are an entity resolution system for an organizational
knowledge platform.

Determine whether the source entity and candidate entity
refer to the same real-world or organizational entity.

Source entity:
Name: {source_name}
Type: {source_type}

Candidate entity:
Name: {candidate_name}
Type: {candidate_type}

Context:
{context}

Return ONLY valid JSON using exactly this format:

{{
    "decision": "MATCH",
    "confidence": 0.95,
    "reason": "short explanation"
}}

Allowed decisions:
- MATCH
- NO_MATCH
- UNCERTAIN

Rules:
1. Use only the provided information.
2. Do not invent facts.
3. Do not decide MATCH based only on name similarity.
4. Consider entity type and contextual evidence.
5. Use UNCERTAIN when the evidence is insufficient.
6. Confidence must be a number between 0 and 1.
7. Keep the reason concise.
8. Return no text outside the JSON.
"""

        response = self.llm_provider.generate(
            prompt,
            response_format="json"
        )

        try:
            data = json.loads(response)
        except (json.JSONDecodeError, TypeError):
            return AIEntityResolutionResult(
                decision="UNCERTAIN",
                confidence=0.0,
                reason="The AI response was not valid JSON."
            )

        if not isinstance(data, dict):
            return AIEntityResolutionResult(
                decision="UNCERTAIN",
                confidence=0.0,
                reason="The AI response must be a JSON object."
            )

        decision = data.get("decision", "UNCERTAIN")
        confidence = data.get("confidence", 0.0)
        reason = data.get("reason", "")

        if not isinstance(decision, str):
            decision = "UNCERTAIN"
        else:
            decision = decision.strip().upper()

        if decision not in {"MATCH", "NO_MATCH", "UNCERTAIN"}:
            decision = "UNCERTAIN"

        try:
            confidence = float(confidence)
        except (TypeError, ValueError):
            confidence = 0.0

        if not math.isfinite(confidence):
            confidence = 0.0

        confidence = max(0.0, min(1.0, confidence))

        if not isinstance(reason, str):
            reason = ""

        return AIEntityResolutionResult(
            decision=decision,
            confidence=confidence,
            reason=reason.strip()
        )
