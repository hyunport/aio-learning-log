"""R3: 노드 한국어 요약기. Credential 격리, 내용 해시 캐시, 무키/오프라인 안전 폴백 (DESIGN.md 6절)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Protocol

from tflow.models import Node, Workflow
from tflow.parser import extract_important_settings

REDACTED = "[REDACTED]"
NO_KEY_MESSAGE = "하는 일: (OPENAI_API_KEY 미설정으로 LLM 요약을 생략합니다. 기본 설정만 표시합니다.)"
DEFAULT_MODEL = "gpt-4.1-mini"

_SENSITIVE_KEY = re.compile(
    r"api[-_]?key|token|secret|password|passwd|credential|authorization|bearer|private[-_]?key|cookie",
    re.IGNORECASE,
)
_SECRET_VALUE_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-~+/=]{8,}"),
    re.compile(r"eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"),  # JWT
]


class NodeExplainer(Protocol):
    def explain(self, node: Node, workflow: Workflow) -> str: ...


class ExplainerUnavailable(Exception):
    """LLM 을 쓸 수 없는 상태(키 없음 등). 폴백 문구로 처리되며 캐시에 저장되지 않는다."""


# ---------------------------------------------------------------- 보안: sanitize

def mask_secrets(text: str) -> str:
    for pattern in _SECRET_VALUE_PATTERNS:
        text = pattern.sub(REDACTED, text)
    return text


def sanitize(value: Any) -> Any:
    """민감 키(credentials, apiKey, token ...)를 제거하고 값에 섞인 비밀 패턴을 마스킹한다.

    - 키 이름이 민감하면 그 항목을 통째로 버린다.
    - `{"name": "Authorization", "value": "..."}` 형태(n8n 헤더/쿼리 파라미터)는 값만 가린다.
    """
    if isinstance(value, dict):
        name = value.get("name")
        name_is_sensitive = isinstance(name, str) and bool(_SENSITIVE_KEY.search(name))
        out: dict[str, Any] = {}
        for k, v in value.items():
            if isinstance(k, str) and _SENSITIVE_KEY.search(k):
                continue
            out[k] = REDACTED if name_is_sensitive and k == "value" else sanitize(v)
        return out
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    if isinstance(value, str):
        return mask_secrets(value)
    return value


# ---------------------------------------------------------------- 컨텍스트 / 캐시 키

def _neighbors(node: Node, workflow: Workflow) -> tuple[list[str], list[str]]:
    incoming = [e.source for e in workflow.main_edges if e.target == node.name]
    outgoing = [
        f"{e.target} ({e.branch_label})" if e.branch_label else e.target
        for e in workflow.main_edges
        if e.source == node.name
    ]
    return incoming, outgoing


def build_context(node: Node, workflow: Workflow) -> dict[str, Any]:
    """LLM 에 보낼 수 있는 모든 입력. `node.credentials` 는 의도적으로 읽지 않는다."""
    incoming, outgoing = _neighbors(node, workflow)
    return {
        "workflow": mask_secrets(workflow.name),
        "name": mask_secrets(node.name),
        "type": node.node_type,
        "incoming": [mask_secrets(n) for n in incoming],
        "outgoing": [mask_secrets(n) for n in outgoing],
        "sub_nodes": [{"name": s.name, "kind": s.kind, "summary": mask_secrets(s.summary)} for s in node.sub_nodes],
        "parameters": sanitize(node.parameters),
    }


def compute_node_cache_key(node: Node, workflow: Workflow) -> str:
    """이름, 타입, sanitize 된 파라미터, sub_nodes, 앞뒤 노드가 바뀌면 달라지는 SHA-256 키."""
    ctx = build_context(node, workflow)
    ctx.pop("workflow")  # 같은 노드 내용이면 파일이 달라도 재사용
    payload = json.dumps(ctx, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


SYSTEM_PROMPT = (
    "당신은 n8n 워크플로우 해설자입니다. 주어진 노드가 이 워크플로우 안에서 하는 일을 "
    "한국어 1~2문장으로만 설명하세요. 목록, 머리말, 코드블록 없이 평문으로 답하세요."
)


def build_prompt(node: Node, workflow: Workflow) -> str:
    ctx = build_context(node, workflow)
    ctx["important_settings"] = sanitize(extract_important_settings(node))
    return "다음 노드를 설명해 주세요.\n" + json.dumps(ctx, ensure_ascii=False, indent=2, default=str)


# ---------------------------------------------------------------- 캐시

def default_cache_path() -> Path:
    base = os.environ.get("TFLOW_CACHE_DIR")
    return (Path(base) if base else Path.home() / ".cache" / "tflow") / "explanations.json"


class ExplanationCache:
    """메모리 dict + JSON 파일 캐시. 디스크 오류는 조용히 무시한다(메모리 캐시만 동작)."""

    def __init__(self, path: Path | str | None = None, persist: bool = True) -> None:
        self.path = Path(path) if path else default_cache_path()
        self.persist = persist
        self._data: dict[str, str] = {}
        if persist:
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self._data = {k: v for k, v in loaded.items() if isinstance(k, str) and isinstance(v, str)}
            except (OSError, ValueError):
                pass

    def get(self, key: str) -> str | None:
        return self._data.get(key)

    def set(self, key: str, value: str) -> None:
        self._data[key] = value
        if not self.persist:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError:
            pass

    def __len__(self) -> int:
        return len(self._data)


# ---------------------------------------------------------------- Explainer 구현

class CachedExplainer:
    """캐시 조회 -> 생성 -> 저장 흐름을 공통 처리한다. 하위 클래스는 `_generate` 만 구현한다."""

    def __init__(self, cache: ExplanationCache | None = None) -> None:
        self.cache = cache if cache is not None else ExplanationCache()

    def _generate(self, node: Node, workflow: Workflow) -> str:
        raise NotImplementedError

    def explain(self, node: Node, workflow: Workflow) -> str:
        """항상 '하는 일: ...' 문자열을 반환하며 예외를 밖으로 던지지 않는다."""
        key = compute_node_cache_key(node, workflow)
        cached = self.cache.get(key)
        if cached:
            return f"하는 일: {cached}"
        try:
            text = " ".join(self._generate(node, workflow).split())
        except ExplainerUnavailable:
            return NO_KEY_MESSAGE
        except Exception as exc:  # 네트워크/인증/쿼터 등 어떤 오류도 UI 를 죽이지 않는다
            # 예외 메시지에 키 조각이 있을 수 있어 클래스 이름만 노출한다
            return f"하는 일: (LLM 요약을 가져오지 못했습니다: {type(exc).__name__}. 기본 설정만 표시합니다.)"
        if not text:
            return "하는 일: (LLM 이 빈 응답을 반환했습니다. 기본 설정만 표시합니다.)"
        text = mask_secrets(text)
        self.cache.set(key, text)
        return f"하는 일: {text}"


class OpenAIExplainer(CachedExplainer):
    def __init__(
        self,
        cache: ExplanationCache | None = None,
        model: str | None = None,
        client: Any | None = None,
    ) -> None:
        super().__init__(cache)
        self.model = model or os.environ.get("TFLOW_MODEL") or DEFAULT_MODEL
        self._client = client

    def _generate(self, node: Node, workflow: Workflow) -> str:
        client = self._client
        if client is None:
            if not os.environ.get("OPENAI_API_KEY"):
                raise ExplainerUnavailable("OPENAI_API_KEY 없음")
            from openai import OpenAI

            client = self._client = OpenAI(timeout=20.0, max_retries=1)
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_prompt(node, workflow)},
            ],
            temperature=0,
            max_tokens=200,
        )
        return response.choices[0].message.content or ""


class FakeExplainer(CachedExplainer):
    """테스트용. LLM 호출 대신 고정 문장을 만들고 `calls`/`prompts` 를 기록한다."""

    def __init__(self, cache: ExplanationCache | None = None, fail: Exception | None = None) -> None:
        super().__init__(cache if cache is not None else ExplanationCache(persist=False))
        self.fail = fail
        self.calls = 0
        self.prompts: list[str] = []

    def _generate(self, node: Node, workflow: Workflow) -> str:
        self.calls += 1
        self.prompts.append(build_prompt(node, workflow))
        if self.fail:
            raise self.fail
        return f"{node.name} 노드는 {node.short_type} 역할을 합니다."
