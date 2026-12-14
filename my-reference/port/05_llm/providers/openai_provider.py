"""공통 메시지를 OpenAI Responses API에 전달한다."""

from openai import OpenAI

from .base import Message
from .config import LLMConfig


class OpenAIProvider:
    def __init__(self, config: LLMConfig) -> None:
        if not config.api_key:
            raise ValueError("OPENAI_API_KEY가 필요합니다.")
        self.client = OpenAI(api_key=config.api_key)
        self.model = config.model

    def generate(self, messages: list[Message], *, temperature: float = 0.2, max_output_tokens: int = 500) -> str:
        response = self.client.responses.create(
            model=self.model,
            input=messages,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        return response.output_text

