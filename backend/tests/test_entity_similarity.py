from app.services.entity_similarity_service import (
    EntitySimilarityService
)
from app.database.database import SessionLocal


db = SessionLocal()

try:

    service = EntitySimilarityService()

    tests = [
        ("Postgres", "TECHNOLOGY"),
        ("PostgreSQL", "TECHNOLOGY"),
        ("Python", "TECHNOLOGY"),
        ("FastAPI", "TECHNOLOGY"),
        ("Neo4j", "TECHNOLOGY"),
        ("AWS", "TECHNOLOGY")
    ]

    for query, entity_type in tests:

        print()
        print(
            f"QUERY: {query} | TYPE: {entity_type}"
        )

        results = service.find_similar_entities(
            db=db,
            name=query,
            entity_type=entity_type,
            limit=5,
            min_similarity=0.70
        )

        if not results:
            print("  No candidates found.")
            continue

        for result in results:

            print(
                f"  {result['name']} | "
                f"{result['entity_type']} | "
                f"{result['similarity']:.4f}"
            )

finally:
    db.close()