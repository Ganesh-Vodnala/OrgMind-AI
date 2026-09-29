from app.engines.intelligence.providers.local_llm_provider import (
    LocalLLMProvider
)

from app.engines.processing.models.entity import Entity

from app.engines.processing.relationship_extractors.implementations.ai_relationship_extractor import (
    AIRelationshipExtractor
)


print("Starting NEW AI relationship extraction test...")

llm_provider = LocalLLMProvider()

extractor = AIRelationshipExtractor(
    llm_provider
)

text = """
Alice uses a laptop for online classes.
Bob bought a smartphone from TechStore.
The teacher explains artificial intelligence to students.
Google provides cloud services to many companies.
Rahul develops a mobile application for his college.
"""

entities = [
    Entity(
        text="Alice",
        entity_type="PERSON",
        start_offset=1,
        end_offset=6
    ),
    Entity(
        text="Bob",
        entity_type="PERSON",
        start_offset=43,
        end_offset=46
    ),
    Entity(
        text="Rahul",
        entity_type="PERSON",
        start_offset=188,
        end_offset=193
    ),
    Entity(
        text="TechStore",
        entity_type="ORGANIZATION",
        start_offset=69,
        end_offset=78
    ),
    Entity(
        text="laptop",
        entity_type="PRODUCT",
        start_offset=13,
        end_offset=19
    ),
    Entity(
        text="smartphone",
        entity_type="PRODUCT",
        start_offset=53,
        end_offset=63
    ),
    Entity(
        text="artificial intelligence",
        entity_type="CONCEPT",
        start_offset=101,
        end_offset=124
    ),
    Entity(
        text="Google",
        entity_type="ORGANIZATION",
        start_offset=129,
        end_offset=135
    ),
    Entity(
        text="cloud services",
        entity_type="CONCEPT",
        start_offset=154,
        end_offset=168
    ),
    Entity(
        text="mobile application",
        entity_type="PRODUCT",
        start_offset=205,
        end_offset=223
    ),
]

print("Extracting relationships...")

relationships = extractor.extract(
    text,
    entities
)

print("\nAI RELATIONSHIPS:")

for relationship in relationships:
    print(
        relationship.source_entity.text,
        "->",
        relationship.relationship_type,
        "->",
        relationship.target_entity.text,
        "|",
        relationship.evidence
    )

print("\nTotal relationships:", len(relationships))

print("\nNEW AI RELATIONSHIP TEST COMPLETED.")