from app.services.processing.processing_service import (
    ProcessingService
)


print("Starting AI processing test...")

processing_service = ProcessingService()

text = """
Vignesh developed the OrgMind AI recommendation engine
using PyTorch and FastAPI. The system is deployed on AWS.
OrgMind AI uses Python and PostgreSQL.
"""

print("Processing document...")

processed_document = processing_service.process(
    text
)

print("\nENTITIES:")

all_entities = []

for chunk in processed_document.chunks:

    for entity in chunk.entities:

        if entity not in all_entities:
            all_entities.append(entity)

for entity in all_entities:

    print(
        entity.text,
        "|",
        entity.entity_type,
        "|",
        entity.start_offset,
        "|",
        entity.end_offset
    )


print("\nRELATIONSHIPS:")

for relationship in processed_document.relationships:

    print(
        relationship.source_entity.text,
        "->",
        relationship.relationship_type,
        "->",
        relationship.target_entity.text,
        "|",
        relationship.evidence
    )


print("\nCLASSIFICATION:")

print(
    processed_document.classification.knowledge_type,
    "|",
    processed_document.classification.confidence
)


print("\nPROCESSING TEST COMPLETED.")