from dataclasses import dataclass
from typing import Optional


@dataclass
class Fact:

    text: str

    confidence: Optional[float] = None

    evidence: Optional[str] = None

    chunk_index: Optional[int] = None