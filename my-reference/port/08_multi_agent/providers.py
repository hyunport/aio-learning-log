"""Agent가 외부 모델 구현 대신 작은 Provider 계약에 의존한다."""

from typing import Protocol


class TextProvider(Protocol):
    def generate(self, prompt: str) -> str: ...


class FakeProvider:
    def generate(self, prompt: str) -> str:
        return f"FAKE_RESULT: {prompt[:40]}"

