from app.engines.intelligence.providers.local_llm_provider import (
    LocalLLMProvider
)
from app.services.ai_entity_resolution_service import (
    AIEntityResolutionService
)


llm_provider = LocalLLMProvider()

service = AIEntityResolutionService(
    llm_provider=llm_provider
)

result = service.resolve(
    source_name="PostgresDB",
    source_type="TECHNOLOGY",
    candidate_name="PostgreSQL",
    candidate_type="TECHNOLOGY",
    context=(
        "The OrgMind AI application uses PostgresDB "
        "for storing organizational data. "
        "The application database is PostgreSQL."
    )
)

print()
print("Decision:", result.decision)
print("Confidence:", result.confidence)
print("Reason:", result.reason)