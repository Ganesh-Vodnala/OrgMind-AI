from app.services.processing.processing_service import ProcessingService


text = """
Alice uses a laptop for online classes.
Bob bought a smartphone from TechStore.
The teacher explains artificial intelligence to students.
Google provides cloud services to many companies.
Rahul develops a mobile application for his college.
"""


print("Starting ProcessingService relationship test...")

service = ProcessingService()

processed_document = service.process(text)

print("\nENTITIES:")
for entity in processed_document.chunks[0].entities:
    print(
        entity.text,
        "->",
        entity.entity_type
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

print(
    "\nTotal relationships:",
    len(processed_document.relationships)
)

print("\nPROCESSING TEST COMPLETED.")