import json
from typing import List

from app.engines.processing.models.fact import Fact
from app.engines.processing.fact_extractors.base.base_fact_extractor import (
    BaseFactExtractor
)
from app.engines.intelligence.base.base_llm_provider import BaseLLMProvider


class AIFactExtractor(BaseFactExtractor):

    def __init__(self, llm_provider: BaseLLMProvider):
        self.llm_provider = llm_provider

    def extract(self, text: str) -> List[Fact]:
        if not text or not text.strip():
            return []

        prompt = f"""
You are a knowledge extraction system for an organizational
knowledge platform.

Your task is to extract ALL meaningful organizational facts
explicitly stated in the provided text.

A fact is a meaningful statement about:
- people
- projects
- technologies
- systems
- organizations
- responsibilities
- actions
- decisions
- dependencies
- processes
- data
- architecture
- documentation
- ownership
- work
- other organizational knowledge

IMPORTANT:
Do not extract only relationships.
Preserve the complete factual meaning of each statement.

Return ONLY valid JSON.

Use exactly this format:

{{
    "facts": [
        {{
            "text": "complete factual statement",
            "confidence": 0.0,
            "evidence": "exact supporting sentence from the text"
        }}
    ]
}}


Rules:
1. Extract ALL meaningful facts explicitly supported by the text.
2. Do not invent information or infer unsupported facts.
3. Preserve the exact names of people, organizations, projects and technologies.
4. Never insert spaces or punctuation inside entity names.
5. Preserve technical names exactly as written, including Neo4j, PostgreSQL, FastAPI and Python.
6. Keep the original factual meaning unchanged.
7. Evidence must be an exact sentence copied from the input text.
8. Avoid duplicate facts.
9. Ignore greetings, formatting noise and meaningless text.
10. Confidence must be a number between 0 and 1.
11. Return valid JSON only, without explanations.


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

        if not isinstance(data, dict):
            return []

        extracted_items = data.get("facts", [])

        if not isinstance(extracted_items, list):
            return []

        facts = []

        for item in extracted_items:
            if not isinstance(item, dict):
                continue

            fact_text = item.get("text")
            confidence = item.get("confidence")
            evidence = item.get("evidence")

            if not fact_text:
                continue

            try:
                confidence = float(confidence) if confidence is not None else None
            except (TypeError, ValueError):
                confidence = None

            if confidence is not None:
                confidence = max(0.0, min(1.0, confidence))

            facts.append(
                Fact(
                    text=fact_text.strip(),
                    confidence=confidence,
                    evidence=evidence.strip() if isinstance(evidence, str) else None
                )
            )

        return facts