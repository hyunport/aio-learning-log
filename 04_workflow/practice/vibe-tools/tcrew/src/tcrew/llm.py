"""LLM 호출부. 파이프라인은 LLMProvider만 알고, 실제 호출 방식은 모른다."""

from __future__ import annotations

import os
from collections import deque
from collections.abc import Collection, Mapping, Sequence
from typing import Protocol

from .models import DEFAULT_MODEL


class LLMProvider(Protocol):
    """역할 이름, 지시문, 입력을 받아 답 글자를 돌려주는 인터페이스."""

    def complete(self, role: str, system_prompt: str, user_input: str) -> str: ...


class FakeProvider:
    """테스트용. 네트워크 없이 답을 돌려 준다.

    - responses: {역할 이름: 답 글자 또는 답 목록}. 글자면 매번 같은 답, 목록이면 부를 때마다 차례로
      꺼내 쓴다 (다 쓰면 RuntimeError). 재작성 단계 이름(writer#2)은 writer로 본다.
    - 정해 둔 답이 없으면 "[역할] 입력"을 에코한다. review_roles의 역할은 첫 줄에 PASS를 붙여,
      검토 판정을 통과하는 기본 검토자처럼 동작한다.
    - calls에 부른 기록이 남는다 (role은 writer#2 같은 단계 이름 그대로).
    """

    def __init__(
        self,
        responses: Mapping[str, str | Sequence[str]] | None = None,
        review_roles: Collection[str] = ("reviewer",),
    ) -> None:
        self.calls: list[dict[str, str]] = []
        self.review_roles = tuple(review_roles)
        self._responses: dict[str, str | deque[str]] = {
            name: (value if isinstance(value, str) else deque(value)) for name, value in (responses or {}).items()
        }

    def complete(self, role: str, system_prompt: str, user_input: str) -> str:
        self.calls.append({"role": role, "system_prompt": system_prompt, "input": user_input})
        base = role.split("#", 1)[0]
        if base in self._responses:
            answer = self._responses[base]
            if isinstance(answer, str):
                return answer
            if not answer:
                raise RuntimeError(f"FakeProvider: '{base}'에 줄 답이 더 없습니다")
            return answer.popleft()
        echo = f"[{role}] {user_input}"
        return f"PASS\n{echo}" if base in self.review_roles else echo


class MissingApiKeyError(RuntimeError):
    """OPENAI_API_KEY 환경 변수가 없을 때."""


class OpenAIProvider:
    """OpenAI Chat Completions 호출. 키는 환경 변수 OPENAI_API_KEY에서만 읽는다."""

    def __init__(self, model: str = DEFAULT_MODEL, temperature: float = 0.2) -> None:
        self.model = model
        self.temperature = temperature
        self._client = None

    def _get_client(self):
        if self._client is None:
            if not os.environ.get("OPENAI_API_KEY"):
                raise MissingApiKeyError(
                    "OPENAI_API_KEY 환경 변수가 없습니다. 예: export OPENAI_API_KEY=... (키는 파일에 쓰지 않습니다)"
                )
            from openai import OpenAI

            self._client = OpenAI()  # 키는 환경 변수에서 SDK가 읽는다
        return self._client

    def complete(self, role: str, system_prompt: str, user_input: str) -> str:
        response = self._get_client().chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input},
            ],
        )
        return (response.choices[0].message.content or "").strip()
