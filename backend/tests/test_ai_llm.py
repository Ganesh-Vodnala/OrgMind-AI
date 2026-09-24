from app.engines.intelligence.providers.local_llm_provider import (
    LocalLLMProvider
)

from app.engines.processing.entity_extractors.implementations.ai_entity_extractor import (
    AIEntityExtractor
)


print("Starting AI entity extraction test...")

llm_provider = LocalLLMProvider()

extractor = AIEntityExtractor(
    llm_provider
)

text = """
Vignesh developed the OrgMind AI recommendation engine
using PyTorch and FastAPI. The system is deployed on AWS.
"""

print("Extracting entities...")

entities = extractor.extract(text)

print("\nAI ENTITIES:")

for entity in entities:
    print(
        f"{entity.text} | "
        f"{entity.entity_type} | "
        f"{entity.start_offset} | "
        f"{entity.end_offset}"
    )

print("\nTest completed.")