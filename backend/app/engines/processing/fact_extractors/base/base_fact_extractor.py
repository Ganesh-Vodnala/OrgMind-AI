from abc import ABC, abstractmethod
from typing import List

from app.engines.processing.models.fact import Fact


class BaseFactExtractor(ABC):

    @abstractmethod
    def extract(
        self,
        text: str
    ) -> List[Fact]:
        pass