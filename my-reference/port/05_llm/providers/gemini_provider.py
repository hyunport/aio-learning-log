"""공통 메시지를 Gemini의 contents 형식으로 변환한다."""

from google import genai

from .base import Message
from .config import LLMConfig


class GeminiProvider:
    def __init__(self, config: LLMConfig) -> None:
        if not config.api_key:
            raise ValueError("GEMINI_API_KEY가 필요합니다.")
        self.client = genai.Client(api_key=config.api_key)
        self.model = config.model

    def generate(self, messages: list[Message], *, temperature: float = 0.2, max_output_tokens: int = 500) -> str:
        prompt = "\n".join(f"{item['role']}: {item['content']}" for item in messages)
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config={"temperature": temperature, "max_output_tokens": max_output_tokens},
        )
        return response.text or ""

