from app.engines.processing.models.entity import Entity
from app.engines.processing.entity_extractors.entity_merge_service import (
    EntityMergeService
)


entities = [
    Entity(
        text="Python",
        entity_type="TECHNOLOGY",
        start_offset=0,
        end_offset=6
    ),
    Entity(
        text="python",
        entity_type="TECHNOLOGY",
        start_offset=10,
        end_offset=16
    ),
    Entity(
        text="FastAPI",
        entity_type="TECHNOLOGY",
        start_offset=20,
        end_offset=27
    ),
    Entity(
        text="FastAPI",
        entity_type="TECHNOLOGY",
        start_offset=30,
        end_offset=37
    ),
    Entity(
        text="Apple",
        entity_type="ORGANIZATION",
        start_offset=40,
        end_offset=45
    ),
    Entity(
        text="Apple",
        entity_type="PRODUCT",
        start_offset=50,
        end_offset=55
    )
]


merged_entities = EntityMergeService.merge(
    entities
)


print("MERGED ENTITIES:")

for entity in merged_entities:
    print(
        entity.text,
        "|",
        entity.entity_type,
        "|",
        entity.start_offset,
        "|",
        entity.end_offset
    )

print("\nTotal:", len(merged_entities))