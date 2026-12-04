
from typing import Literal

from ollama import chat

from app.engines.intelligence.base.base_llm_provider import (
    BaseLLMProvider
)


class LocalLLMProvider(BaseLLMProvider):

    def __init__(self, model_name: str = "qwen3:4b"):
        self.model_name = model_name

    def generate(
        self,
        prompt: str,
        response_format: Literal["text", "json"] = "text"
    ) -> str:

        response = chat(
            model=self.model_name,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            think=False,
            stream=False,
            format="json" if response_format == "json" else "",
            options={
                "temperature": 0,
                "seed": 42,
                "num_predict": 1024
            }
        )

        content = response.message.content

        if not content or not content.strip():
            raise RuntimeError(
                "Ollama returned an empty response."
            )

        return content.strip()
