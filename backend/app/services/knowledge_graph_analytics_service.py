from app.repositories.neo4j_repository import Neo4jRepository


class KnowledgeGraphAnalyticsService:

    def __init__(self):

        self.neo4j_repository = Neo4jRepository()

    def get_entity_connection_counts(self):

        return (
            self.neo4j_repository
            .get_entity_connection_counts()
        )
    def get_graph_statistics(self):
        return (
            self.neo4j_repository
            .get_graph_statistics()
        )
    def get_entity_neighbors(
        self,
        entity_name: str
    ):

        return (
            self.neo4j_repository
            .get_entity_neighbors(entity_name)
        )
    def get_relationship_type_distribution(self):
        return (
            self.neo4j_repository
            .get_relationship_type_distribution()
        )
    def close(self):

        self.neo4j_repository.close()