from app.database.database import SessionLocal
from app.services.entity_resolution_service import EntityResolutionService


db = SessionLocal()

try:
    result = EntityResolutionService.resolve(
        db=db,
        name="PostgresDB",
        entity_type="TECHNOLOGY"
    )

    print()
    print("Method:", result.method)
    print("Entity:", result.entity)
    print("Candidates:")

    for candidate in result.candidates:
        print(
            f"{candidate['name']} | "
            f"{candidate['entity_type']} | "
            f"{candidate['similarity']:.4f}"
        )

finally:
    db.close()