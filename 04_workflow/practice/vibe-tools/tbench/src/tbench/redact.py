from __future__ import annotations

import re
from typing import Any

SENSITIVE_HEADER_MARKERS = (
    "authorization",
    "api-key",
    "apikey",
    "x-api-key",
    "token",
    "secret",
    "password",
    "cookie",
)

SK_PATTERN = re.compile(r"\bsk-[A-Za-z0-9_-]{3,}")
BEARER_PATTERN = re.compile(r"(?i)\bBearer\s+\S+")


def parse_headers(raw_headers: list[str] | None) -> dict[str, str]:
    """Parse ['K: V', ...] into a dict."""
    headers: dict[str, str] = {}
    for item in raw_headers or []:
        if ":" not in item:
            raise ValueError(f"Invalid header format (expected 'Key: Value'): {item!r}")
        key, value = item.split(":", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"Empty header name in {item!r}")
        headers[key] = value.strip()
    return headers


def is_sensitive_header_name(name: str) -> bool:
    lowered = name.strip().lower()
    return any(marker in lowered for marker in SENSITIVE_HEADER_MARKERS)


def redact_text(text: str) -> str:
    """Mask sk-... and Bearer tokens in a string."""
    masked = SK_PATTERN.sub("***", text)
    masked = BEARER_PATTERN.sub("Bearer ***", masked)
    return masked


def redact_headers(headers: dict[str, str] | None) -> dict[str, str]:
    """Return a copy of headers with sensitive values replaced by '***'."""
    if not headers:
        return {}
    out: dict[str, str] = {}
    for key, value in headers.items():
        if is_sensitive_header_name(key) or SK_PATTERN.search(value) or BEARER_PATTERN.search(value):
            out[key] = "***"
        else:
            out[key] = redact_text(value)
    return out


def redact_obj(value: Any) -> Any:
    """Recursively mask sensitive strings and header maps before saving to disk."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for k, v in value.items():
            key_str = str(k)
            if is_sensitive_header_name(key_str) and isinstance(v, str):
                result[key_str] = "***"
            else:
                result[key_str] = redact_obj(v)
        return result
    if isinstance(value, list):
        return [redact_obj(item) for item in value]
    return value
