import re

from neo4j import GraphDatabase

from app.core.config import settings


class Neo4jRepository:

    def __init__(self):

        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(
                settings.NEO4J_USERNAME,
                settings.NEO4J_PASSWORD
            )
        )

    def verify_connection(self) -> bool:

        try:

            with self.driver.session() as session:

                result = session.run(
                    "RETURN 1 AS value"
                )

                record = result.single()

                return record["value"] == 1

        except Exception:

            return False

    def upsert_entity(
        self,
        entity_id:int,
        name: str,
        entity_type: str
    ):

        with self.driver.session() as session:

            result = session.run(
                """
                MERGE (e:Entity {
                    entity_id: $entity_id
                })
                SET e.name = $name,
                    e.type = $entity_type
                RETURN e
                """,
                entity_id=entity_id,
                name=name,
                entity_type=entity_type
            )

            return result.single()
    def upsert_relationship(
        self,
        source_entity_id: int,
        target_entity_id: int,
        relationship_type: str,
        confidence: float | None = None,
        evidence: str | None = None
    ):

        normalized_type = relationship_type.strip().upper()

        # Allow only safe Cypher relationship-type identifiers.
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", normalized_type):
            raise ValueError(
                f"Invalid Neo4j relationship type: {relationship_type!r}"
            )

        with self.driver.session() as session:

            query = f"""
                MATCH (source:Entity {{
                    entity_id: $source_entity_id
                }})

                MATCH (target:Entity {{
                    entity_id: $target_entity_id
                }})

                MERGE (source)-[r:{normalized_type}]->(target)

                SET r.confidence = $confidence,
                    r.evidence = $evidence

                RETURN r
            """

            result = session.run(
                query,
                source_entity_id=source_entity_id,
                target_entity_id=target_entity_id,
                confidence=confidence,
                evidence=evidence
            )

            return result.single()
    def get_entity_connection_counts(self):

        with self.driver.session() as session:

            result = session.run(
                """
                MATCH (e:Entity)
                OPTIONAL MATCH (e)-[r]-()
                RETURN
                    e.name AS name,
                    e.type AS entity_type,
                    count(r) AS connection_count
                ORDER BY connection_count DESC
                """
            )

            return [
                {
                    "name": record["name"],
                    "entity_type": record["entity_type"],
                    "connection_count": record["connection_count"]
                }
                for record in result
            ]
    def get_graph_statistics(self):

        with self.driver.session() as session:
        
            entity_count_result = session.run(
                """
                MATCH (e:Entity)
                RETURN count(e) AS entity_count
                """
            )
    
            entity_count = (
                entity_count_result.single()["entity_count"]
            )
    
            relationship_count_result = session.run(
                """
                MATCH ()-[r]->()
                RETURN count(r) AS relationship_count
                """
            )
    
            relationship_count = (
                relationship_count_result.single()["relationship_count"]
            )
    
            entity_types_result = session.run(
                """
                MATCH (e:Entity)
                RETURN
                    e.type AS entity_type,
                    count(e) AS count
                ORDER BY count DESC
                """
            )
    
            entity_types = [
                {
                    "entity_type": record["entity_type"],
                    "count": record["count"]
                }
                for record in entity_types_result
            ]
    
            relationship_types_result = session.run(
                """
                MATCH ()-[r]->()
                RETURN
                    type(r) AS relationship_type,
                    count(r) AS count
                ORDER BY count DESC
                """
            )
    
            relationship_types = [
                {
                    "relationship_type": record["relationship_type"],
                    "count": record["count"]
                }
                for record in relationship_types_result
            ]
    
            return {
                "entity_count": entity_count,
                "relationship_count": relationship_count,
                "entity_types": entity_types,
                "relationship_types": relationship_types
            }

    def get_relationship_type_distribution(self):
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH ()-[r]->()
                RETURN
                    type(r) AS relationship_type,
                    count(r) AS count
                ORDER BY count DESC
                """
            )

            return [
                {
                    "relationship_type": record["relationship_type"],
                    "count": record["count"]
                }
                for record in result
            ]
    def get_entity_neighbors(
        self,
        entity_name: str
    ):

        with self.driver.session() as session:

            result = session.run(
                """
                MATCH (e:Entity)-[r]-(neighbor:Entity)
                WHERE e.name = $entity_name
                RETURN
                    e.name AS entity_name,
                    type(r) AS relationship_type,
                    neighbor.name AS neighbor_name,
                    neighbor.type AS neighbor_type
                ORDER BY neighbor.name
                """,
                entity_name=entity_name
            )

            return [
                {
                    "entity_name": record["entity_name"],
                    "relationship_type": record["relationship_type"],
                    "neighbor_name": record["neighbor_name"],
                    "neighbor_type": record["neighbor_type"]
                }
                for record in result
            ]
    def close(self):

        self.driver.close()