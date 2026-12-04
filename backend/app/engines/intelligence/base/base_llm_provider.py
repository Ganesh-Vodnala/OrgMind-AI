
from abc import ABC, abstractmethod
from typing import Literal


class BaseLLMProvider(ABC):

    @abstractmethod
    def generate(
        self,
        prompt: str,
        response_format: Literal["text", "json"] = "text"
    ) -> str:
        pass
