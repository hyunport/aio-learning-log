"""Ollama의 로컬 /api/chat API를 호출한다."""

import httpx

from .base import Message
from .config import LLMConfig


class OllamaProvider:
    def __init__(self, config: LLMConfig) -> None:
        self.base_url = (config.base_url or "http://localhost:11434").rstrip("/")
        self.model = config.model

    def generate(self, messages: list[Message], *, temperature: float = 0.2, max_output_tokens: int = 500) -> str:
        response = httpx.post(
            f"{self.base_url}/api/chat",
            json={
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": temperature, "num_predict": max_output_tokens},
            },
            timeout=60,
        )
        response.raise_for_status()
        return response.json()["message"]["content"]

