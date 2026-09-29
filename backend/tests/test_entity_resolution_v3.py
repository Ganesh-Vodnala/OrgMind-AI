from app.database.database import SessionLocal
from app.services.entity_resolution_service import (
    EntityResolutionService
)


db = SessionLocal()

try:
    result = EntityResolutionService.resolve(
        db=db,
        name="PostgresDB",
        entity_type="TECHNOLOGY",
        context=(
            "The OrgMind AI application uses PostgresDB "
            "for storing organizational data. "
            "The application database is PostgreSQL."
        )
    )

    print()
    print("Resolution method:", result.method)
    print("Resolved entity:", result.entity)

    print("Candidates:")

    for candidate in result.candidates:
        print(
            f"  {candidate['name']} | "
            f"{candidate['entity_type']} | "
            f"{candidate['similarity']:.4f}"
        )

finally:
    db.close()