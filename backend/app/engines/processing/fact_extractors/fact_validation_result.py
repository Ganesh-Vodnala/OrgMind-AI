from dataclasses import dataclass
from typing import List

from app.engines.processing.models.fact import Fact


@dataclass
class RejectedFact:

    fact: Fact

    reason: str


@dataclass
class FactValidationResult:

    valid_facts: List[Fact]

    rejected_facts: List[RejectedFact]