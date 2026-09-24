from app.engines.processing.models.entity import Entity
from app.engines.processing.models.relationship import Relationship

from app.engines.processing.relationship_extractors.relationship_merge_service import (
    RelationshipMergeService
)


print("Starting relationship merge test...")


orgmind = Entity(
    text="OrgMind AI",
    entity_type="PROJECT",
    start_offset=0,
    end_offset=10
)

python = Entity(
    text="Python",
    entity_type="TECHNOLOGY",
    start_offset=20,
    end_offset=26
)

fastapi = Entity(
    text="FastAPI",
    entity_type="TECHNOLOGY",
    start_offset=30,
    end_offset=37
)


relationships = [

    Relationship(
        source_entity=orgmind,
        target_entity=python,
        relationship_type="USES",
        evidence="OrgMind AI uses Python."
    ),

    Relationship(
        source_entity=orgmind,
        target_entity=python,
        relationship_type="USES",
        evidence="OrgMind AI uses Python."
    ),

    Relationship(
        source_entity=orgmind,
        target_entity=fastapi,
        relationship_type="USES",
        evidence="OrgMind AI uses FastAPI."
    ),

    Relationship(
        source_entity=orgmind,
        target_entity=python,
        relationship_type="DEPENDS_ON",
        evidence="OrgMind AI depends on Python."
    )
]


merged_relationships = RelationshipMergeService.merge(
    relationships
)


print("\nMERGED RELATIONSHIPS:")

for relationship in merged_relationships:

    print(
        relationship.source_entity.text,
        "->",
        relationship.relationship_type,
        "->",
        relationship.target_entity.text
    )


print(
    "\nTotal:",
    len(merged_relationships)
)

print("\nRELATIONSHIP MERGE TEST COMPLETED.")
