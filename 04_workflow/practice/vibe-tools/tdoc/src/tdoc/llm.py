"""LLM provider boundary: deterministic FakeLLM and lazy OpenAILLM (gpt-4.1-mini, temp 0)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
import math
import os
import re
from typing import Any

from .config import InputError, TDocError


class LLMCall(tuple):
    """(prompt, system_message) tuple with attribute and dict-key access."""

    def __new__(cls, prompt: str, system_message: str = "") -> LLMCall:
        return super().__new__(cls, (prompt, system_message))

    @property
    def prompt(self) -> str:
        return super().__getitem__(0)

    @property
    def system_message(self) -> str:
        return super().__getitem__(1)

    def __getitem__(self, key: int | slice | str) -> Any:
        if key == "prompt":
            return super().__getitem__(0)
        if key == "system_message":
            return super().__getitem__(1)
        return super().__getitem__(key)


def _default_fake_answer(prompt: str) -> str:
    """Extract a grounded line from excerpt [1] when FakeLLM() is used with no fixed response."""
    match = re.search(r"\[1\][^\n]*\n+(.*?)(?:\n\n\[\d+\]|\Z)", prompt, flags=re.DOTALL)
    if match:
        body = match.group(1).strip()
        for raw_line in body.splitlines():
            line = raw_line.lstrip("#>-* ").strip()
            if len(line) >= 2:
                line = re.sub(r"\[(\d+)\]", "", line).strip()
                if line:
                    return f"{line} [1]"
    return "테스트 응답입니다 [1]."


class FakeLLM:
    """In-memory fake LLM that records calls and returns injected responses without network/key."""

    provider_name = "fake"
    model = "fake-llm"

    def __init__(
        self,
        response: str | Callable[..., str] | Sequence[str] | None = None,
        *,
        responses: Sequence[str] | None = None,
    ) -> None:
        if responses is not None:
            self.responses: list[str] | None = list(responses)
            self.response: str | Callable[..., str] | None = None
        elif isinstance(response, (list, tuple)):
            self.responses = list(response)
            self.response = None
        else:
            self.responses = None
            self.response = response

        self.calls: list[LLMCall] = []
        self.call_count: int = 0
        self.prompts: list[str] = []
        self.system_messages: list[str] = []
        self.last_prompt: str | None = None
        self.last_system_message: str | None = None

    def generate(self, prompt: str, system_message: str = "") -> str:
        call = LLMCall(prompt, system_message)
        self.calls.append(call)
        self.call_count += 1
        self.prompts.append(prompt)
        self.system_messages.append(system_message)
        self.last_prompt = prompt
        self.last_system_message = system_message

        if self.responses is not None and len(self.responses) > 0:
            item = self.responses.pop(0)
            return str(item)
        if callable(self.response):
            try:
                return str(self.response(prompt, system_message))
            except TypeError:
                return str(self.response(prompt))
        if self.response is not None:
            return str(self.response)
        return _default_fake_answer(prompt)

    def __repr__(self) -> str:
        return f"FakeLLM(call_count={self.call_count})"


class OpenAILLM:
    """OpenAI chat model adapter (gpt-4.1-mini, temperature 0) with lazy API key reading."""

    provider_name = "openai"
    model = "gpt-4.1-mini"
    temperature = 0

    def __init__(
        self,
        *,
        model: str = "gpt-4.1-mini",
        temperature: float = 0,
        client: Any = None,
    ) -> None:
        if not isinstance(model, str) or not model.strip():
            raise InputError("LLM model must be a non-empty string")
        if (
            isinstance(temperature, bool)
            or not isinstance(temperature, (int, float))
            or not math.isfinite(temperature)
            or temperature < 0
        ):
            raise InputError("temperature must be a non-negative finite number")
        self.model = model.strip()
        self.temperature = 0 if temperature == 0 else float(temperature)
        self.calls: list[LLMCall] = []
        self.call_count: int = 0
        self._client = client

    def _get_client(self) -> Any:
        if self._client is None:
            key = os.environ.get("OPENAI_API_KEY")
            if not key or not key.strip():
                raise InputError("OPENAI_API_KEY is required")
            try:
                from openai import OpenAI

                self._client = OpenAI(api_key=key.strip(), max_retries=0, timeout=30.0)
            except Exception:
                raise TDocError("Unable to initialize LLM provider") from None
        return self._client

    def generate(self, prompt: str, system_message: str = "") -> str:
        client = self._get_client()
        self.call_count += 1
        self.calls.append(LLMCall(prompt, system_message))

        messages: list[dict[str, str]] = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": prompt})

        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
            )
            content = response.choices[0].message.content
            if not isinstance(content, str):
                return ""
            return content.strip()
        except TDocError:
            raise
        except Exception:
            raise TDocError("LLM generation request failed") from None

    def __repr__(self) -> str:
        return f"OpenAILLM(model={self.model!r}, temperature={self.temperature!r})"
