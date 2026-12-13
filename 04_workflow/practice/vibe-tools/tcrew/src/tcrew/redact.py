"""출력 · 기록에 API 키가 섞여 나가지 않게 가린다."""

from __future__ import annotations

import os
import re

_KEY_PATTERN = re.compile(r"sk-[A-Za-z0-9_\-*.]{4,}")


def redact(text: str) -> str:
    key = os.environ.get("OPENAI_API_KEY")
    if key:
        text = text.replace(key, "***")
    return _KEY_PATTERN.sub("sk-***", text)
