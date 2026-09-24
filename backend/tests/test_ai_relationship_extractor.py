from app.engines.intelligence.providers.local_llm_provider import (
    LocalLLMProvider
)

from app.engines.processing.models.entity import Entity

from app.engines.processing.relationship_extractors.implementations.ai_relationship_extractor import (
    AIRelationshipExtractor
)


print("Starting AI relationship extraction test...")

llm_provider = LocalLLMProvider()

extractor = AIRelationshipExtractor(
    llm_provider
)

text = """
Vignesh developed the OrgMind AI recommendation engine
using PyTorch and FastAPI. The system is deployed on AWS.
OrgMind AI uses Python and PostgreSQL.
"""

entities = [
    Entity(
        text="Vignesh",
        entity_type="PERSON",
        start_offset=1,
        end_offset=8
    ),
    Entity(
        text="OrgMind AI",
        entity_type="PROJECT",
        start_offset=22,
        end_offset=32
    ),
    Entity(
        text="PyTorch",
        entity_type="TECHNOLOGY",
        start_offset=61,
        end_offset=68
    ),
    Entity(
        text="FastAPI",
        entity_type="TECHNOLOGY",
        start_offset=73,
        end_offset=80
    ),
    Entity(
        text="AWS",
        entity_type="ORGANIZATION",
        start_offset=108,
        end_offset=111
    ),
    Entity(
        text="Python",
        entity_type="TECHNOLOGY",
        start_offset=129,
        end_offset=135
    ),
    Entity(
        text="PostgreSQL",
        entity_type="TECHNOLOGY",
        start_offset=140,
        end_offset=150
    )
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

print("\nAI RELATIONSHIP TEST COMPLETED.")
