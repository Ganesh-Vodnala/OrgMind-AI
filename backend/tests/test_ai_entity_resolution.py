
from app.services.ai_entity_resolution_service import (
    AIEntityResolutionService
)


class MockLLMProvider:

    def __init__(self, response):
        self.response = response

    def generate(self, prompt, response_format="text"):
        assert response_format == "json"
        return self.response


def create_service(response):
    provider = MockLLMProvider(response)
    return AIEntityResolutionService(provider)


def test_valid_match():
    service = create_service(
        '{"decision": "MATCH", "confidence": 0.95, '
        '"reason": "Same database technology."}'
    )

    result = service.resolve(
        "PostgresDB",
        "TECHNOLOGY",
        "PostgreSQL",
        "TECHNOLOGY",
        "Application database context."
    )

    assert result.decision == "MATCH"
    assert result.confidence == 0.95
    assert result.reason == "Same database technology."


def test_invalid_json():
    service = create_service("Invalid JSON")

    result = service.resolve("A", "TECHNOLOGY", "B", "TECHNOLOGY", "")

    assert result.decision == "UNCERTAIN"
    assert result.confidence == 0.0


def test_json_array():
    service = create_service('["MATCH", 0.95]')

    result = service.resolve("A", "TECHNOLOGY", "B", "TECHNOLOGY", "")

    assert result.decision == "UNCERTAIN"
    assert result.confidence == 0.0


def test_invalid_decision():
    service = create_service(
        '{"decision": "MAYBE", "confidence": 0.99, "reason": "Unknown"}'
    )

    result = service.resolve("A", "TECHNOLOGY", "B", "TECHNOLOGY", "")

    assert result.decision == "UNCERTAIN"


def test_confidence_above_one():
    service = create_service(
        '{"decision": "MATCH", "confidence": 1.5, "reason": "Test"}'
    )

    result = service.resolve("A", "TECHNOLOGY", "B", "TECHNOLOGY", "")

    assert result.confidence == 1.0


def test_negative_confidence():
    service = create_service(
        '{"decision": "MATCH", "confidence": -0.5, "reason": "Test"}'
    )

    result = service.resolve("A", "TECHNOLOGY", "B", "TECHNOLOGY", "")

    assert result.confidence == 0.0


def test_nan_confidence():
    service = create_service(
        '{"decision": "MATCH", "confidence": NaN, "reason": "Test"}'
    )

    result = service.resolve("A", "TECHNOLOGY", "B", "TECHNOLOGY", "")

    assert result.confidence == 0.0


def test_invalid_reason_type():
    service = create_service(
        '{"decision": "MATCH", "confidence": 0.95, "reason": 123}'
    )

    result = service.resolve("A", "TECHNOLOGY", "B", "TECHNOLOGY", "")

    assert result.reason == ""


def test_case_insensitive_decision():
    service = create_service(
        '{"decision": "match", "confidence": 0.95, "reason": "Same entity"}'
    )

    result = service.resolve("A", "TECHNOLOGY", "B", "TECHNOLOGY", "")

    assert result.decision == "MATCH"


if __name__ == "__main__":
    tests = [
        test_valid_match,
        test_invalid_json,
        test_json_array,
        test_invalid_decision,
        test_confidence_above_one,
        test_negative_confidence,
        test_nan_confidence,
        test_invalid_reason_type,
        test_case_insensitive_decision,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nAll {len(tests)} tests passed.")
