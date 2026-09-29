from dataclasses import dataclass
from typing import Any, List


@dataclass
class EntityResolutionResult:

    entity: Any | None

    method: str

    candidates: List[dict]