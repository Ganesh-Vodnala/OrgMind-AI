from app.engines.intelligence.providers.local_llm_provider import LocalLLMProvider
from app.engines.processing.entity_extractors.implementations.ai_entity_extractor import (
    AIEntityExtractor
)


text = """
Alice uses a laptop for online classes.
Bob bought a smartphone from TechStore.
The teacher explains artificial intelligence to students.
Google provides cloud services to many companies.
Rahul develops a mobile application for his college.
"""


print("Starting NEW AI entity extraction test...")

llm_provider = LocalLLMProvider()

extractor = AIEntityExtractor(llm_provider)

entities = extractor.extract(text)

print("\nAI ENTITIES:")

for entity in entities:
    print(
        entity.text,
        "->",
        entity.entity_type
    )

print(
    "\nTotal entities:",
    len(entities)
)

print("\nNEW AI ENTITY TEST COMPLETED.")