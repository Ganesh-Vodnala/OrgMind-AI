
from app.engines.processing.models.entity import Entity
from app.engines.processing.entity_extractors.entity_merge_service import (
    EntityMergeService
)


def test_generic_concept_promoted_to_specific_type():
    entities = [
        Entity("PostgreSQL", "CONCEPT", 0, 10),
        Entity("PostgreSQL", "TECHNOLOGY", 0, 10),
    ]

    result = EntityMergeService.merge(entities)

    assert len(result) == 1
    assert result[0].entity_type == "TECHNOLOGY"


def test_redis_and_redis_sentinel_remain_separate():
    entities = [
        Entity("Redis", "TECHNOLOGY", 0, 5),
        Entity("Redis Sentinel", "TECHNOLOGY", 10, 24),
    ]

    result = EntityMergeService.merge(entities)

    assert len(result) == 2


def test_repeated_mentions_at_different_offsets_are_preserved():
    entities = [
        Entity("Python", "TECHNOLOGY", 0, 6),
        Entity("python", "TECHNOLOGY", 10, 16),
        Entity("Redis", "TECHNOLOGY", 20, 25),
        Entity("Redis", "TECHNOLOGY", 50, 55),
    ]

    result = EntityMergeService.merge(entities)

    assert len(result) == 4
    assert [entity.start_offset for entity in result] == [0, 10, 20, 50]


def test_distinct_entity_types_are_preserved():
    entities = [
        Entity("Apple", "ORGANIZATION", 0, 5),
        Entity("Apple", "PRODUCT", 10, 15),
    ]

    result = EntityMergeService.merge(entities)

    assert len(result) == 2


def test_same_mention_from_two_extractors_is_deduplicated():
    entities = [
        Entity("Redis", "TECHNOLOGY", 0, 5),
        Entity("Redis", "TECHNOLOGY", 0, 5),
    ]

    result = EntityMergeService.merge(entities)

    assert len(result) == 1
