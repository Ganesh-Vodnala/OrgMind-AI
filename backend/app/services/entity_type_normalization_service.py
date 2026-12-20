
class EntityTypeNormalizationService:

    CANONICAL_TYPES = {
        "PERSON",
        "ORGANIZATION",
        "PROJECT",
        "TECHNOLOGY",
        "PRODUCT",
        "TEAM",
        "SYSTEM",
        "DOCUMENT",
        "LOCATION",
        "CONCEPT",
        "SERVICE",
    }

    TYPE_ALIASES = {
        "FRAMEWORK": "TECHNOLOGY",
        "LIBRARY": "TECHNOLOGY",
        "PLATFORM": "TECHNOLOGY",
        "DATABASE": "TECHNOLOGY",
        "PROGRAMMING_LANGUAGE": "TECHNOLOGY",
        "LANGUAGE": "TECHNOLOGY",
        "TOOL": "TECHNOLOGY",
        "APPLICATION": "PRODUCT",
        "APP": "PRODUCT",
    }

    @classmethod
    def normalize(cls, entity_type: str) -> str:

        if not entity_type:
            return "CONCEPT"

        normalized_type = entity_type.strip().upper()

        if normalized_type in cls.CANONICAL_TYPES:
            return normalized_type

        if normalized_type in cls.TYPE_ALIASES:
            return cls.TYPE_ALIASES[normalized_type]

        return "CONCEPT"
