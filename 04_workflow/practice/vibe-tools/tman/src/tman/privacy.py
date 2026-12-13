"""Fail-closed filtering shared by context, LLM, and cache boundaries."""

from __future__ import annotations

import hashlib
from pathlib import Path
import re
import shlex

from .contracts import Failure, Result, SafeContext

_ASSIGNMENT = re.compile(
    r'''(?ix)(["']?(?:[\w.-]*(?:api[_-]?key|access[_-]?key|secret|token|password|passwd|credential)[\w.-]*)["']?\s*[:=]\s*)'''
    r'''(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\s,;]+)'''
)
_SECRETS = re.compile(
    r"sk-[A-Za-z0-9_-]{6,}|(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{8,}"
    r"|AKIA[A-Z0-9]{16}|\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"
)
_BEARER = re.compile(r"(?i)\bBearer\s+[^\s\"'<>]+")
_PEM = re.compile(r"-----BEGIN [^-]*(?:PRIVATE KEY|CERTIFICATE)-----.*?(?:-----END [^-]+-----|\Z)", re.S)


def digest_parts(*parts: str) -> str:
    digest = hashlib.sha256()
    for part in parts:
        encoded = part.encode("utf-8")
        digest.update(len(encoded).to_bytes(8, "big"))
        digest.update(encoded)
    return digest.hexdigest()


def redact(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    text = _PEM.sub("***", text)
    text = _ASSIGNMENT.sub(lambda match: match.group(1) + "***", text)
    text = _BEARER.sub("Bearer ***", text)
    return _SECRETS.sub("***", text)


def redact_json(value):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [redact_json(item) for item in value]
    if isinstance(value, tuple):
        return [redact_json(item) for item in value]
    if isinstance(value, dict):
        return {redact(str(key)): ("***" if re.search(
            r"(?i)(api[_-]?key|access[_-]?key|secret|token|password|passwd|credential)", str(key))
            else redact_json(item)) for key, item in value.items()}
    if value is None or type(value) in (bool, int, float):
        return value
    raise TypeError("unsupported JSON value")


def blocked_file(path: Path) -> bool:
    name = path.name.lower()
    return (
        name == ".env" or name.startswith(".env.")
        or name in {"id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", ".netrc",
                    ".npmrc", ".pypirc", "credentials", "credentials.json",
                    "secrets.json", "secrets.yaml", "secrets.yml"}
        or name.endswith((".pem", ".key", ".p12", ".pfx", ".crt", ".cer", ".kdbx"))
        or any(part.lower() in {".ssh", ".aws", ".gnupg", ".kube"} for part in path.parts)
    )


def safe_context(*, file_path: str | None = None, cursor_line: int | None = None,
                 snippet: str | None = None, goal: str = "") -> SafeContext:
    goal = " ".join(redact(goal).split())
    path = redact(file_path) if file_path is not None else None
    text = redact(snippet) if snippet is not None else None
    if text is not None:
        text = "\n".join(text.splitlines()[:30])
    if path is None:
        cursor_line = None
        text = None
    fingerprint = digest_parts(path or "", goal, text or "", str(cursor_line or ""))
    return SafeContext(path, cursor_line, text, goal, fingerprint)


def sanitize_context(context: SafeContext) -> SafeContext:
    """Re-filter externally supplied DTOs instead of trusting their fingerprint."""
    if context.file_path is not None and blocked_file(Path(context.file_path)):
        return safe_context(goal=context.goal)
    if context.cursor_line is not None and (
        type(context.cursor_line) is not int or context.cursor_line < 1
    ):
        return safe_context(goal=context.goal)
    return safe_context(file_path=context.file_path, cursor_line=context.cursor_line,
                        snippet=context.snippet, goal=context.goal)


def validate_recommendation(command: str, current_command: str) -> Result[str]:
    """Accept a single simple invocation; no execution is performed."""
    issue = Failure("INVALID_RESPONSE", "안전하지 않은 추천 명령을 제외했습니다")
    if not isinstance(command, str) or not command.strip() or redact(command) != command:
        return Result.failure(issue)
    if any(ord(char) < 32 or ord(char) == 127 for char in command):
        return Result.failure(issue)
    if any(char in command for char in ";|&<>`$()!#"):
        return Result.failure(issue)
    try:
        tokens = shlex.split(command, posix=True)
    except ValueError:
        return Result.failure(issue)
    if not tokens or tokens[0] != current_command:
        return Result.failure(issue)
    return Result.success(command.strip())
