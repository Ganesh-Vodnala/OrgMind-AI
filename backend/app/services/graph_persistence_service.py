from typing import List

from app.models.entity import Entity
from app.models.relationship import Relationship
from app.repositories.neo4j_repository import Neo4jRepository


class GraphPersistenceService:

    def __init__(self):

        self.neo4j_repository = Neo4jRepository()

    def persist_entities(
        self,
        entities: List[Entity]
    ):

        for entity in entities:

            self.neo4j_repository.upsert_entity(
                entity_id=entity.id,
                name=entity.name,
                entity_type=entity.entity_type
            )

    def persist_relationships(
        self,
        relationships: List[Relationship]
    ):

        for relationship in relationships:

            self.neo4j_repository.upsert_relationship(
                source_entity_id=relationship.source_entity.id,
                target_entity_id=relationship.target_entity.id,
                relationship_type=relationship.relationship_type,
                confidence=relationship.confidence,
                evidence=relationship.evidence
            )

    def close(self):

        self.neo4j_repository.close()