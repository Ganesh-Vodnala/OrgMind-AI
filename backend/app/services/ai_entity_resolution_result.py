from dataclasses import dataclass


@dataclass
class AIEntityResolutionResult:
    decision: str
    confidence: float
    reason: str