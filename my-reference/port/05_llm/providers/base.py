"""모든 모델 제공자가 따라야 하는 최소 계약."""

from typing import Protocol, TypedDict


class Message(TypedDict):
    role: str
    content: str


class LLMProvider(Protocol):
    def generate(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.2,
        max_output_tokens: int = 500,
    ) -> str: ...

