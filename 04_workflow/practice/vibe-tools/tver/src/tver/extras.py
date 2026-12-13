"""Secret checks and workflow-only folder selection."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import json
import re

from .engine import is_workflow


# Recognize common credential formats without printing the matching value.
_VALUE_PATTERNS = (
    re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{16,}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{20,}\b", re.IGNORECASE),
)
_KEY_NAME = re.compile(r"(?:api[_-]?key|access[_-]?token|auth(?:orization)?|client[_-]?secret|password|private[_-]?key|secret)", re.IGNORECASE)
_OPAQUE = re.compile(r"[A-Za-z0-9_./+=-]{24,}")
_AUTH_CHOICES = {"predefinedCredentialType", "genericCredentialType"}


def _literal(value: str) -> bool:
    """n8n expressions and explicit environment references are not embedded keys."""
    stripped = value.strip()
    return not (stripped.startswith("=") and "{{" in stripped) and not stripped.startswith(("${", "$env.", "{{"))


def secret_locations(value: Any, path: str = "$", key_name: str = "") -> list[str]:
    """Return JSON paths of likely secrets; never return their values."""
    if isinstance(value, dict):
        found: list[str] = []
        for key, item in value.items():
            found.extend(secret_locations(item, f"{path}.{key}", key))
        return found
    if isinstance(value, list):
        found = []
        for index, item in enumerate(value):
            found.extend(secret_locations(item, f"{path}[{index}]", key_name))
        return found
    if not isinstance(value, str) or not _literal(value):
        return []
    if any(pattern.search(value) for pattern in _VALUE_PATTERNS):
        return [path]
    # Named secret fields with long opaque literals also need protection.
    if _KEY_NAME.search(key_name) and value.strip() not in _AUTH_CHOICES and _OPAQUE.fullmatch(value.strip()):
        return [path]
    return []


def assert_no_secrets(workflow: Any) -> None:
    """Reject suspected secrets with a redacted, location-only diagnostic."""
    locations = secret_locations(workflow)
    if locations:
        raise ValueError("possible secret found; save refused at " + ", ".join(locations[:5]))


def workflow_files(directory: str | Path) -> tuple[list[Path], list[Path]]:
    """Return (workflow JSON files, skipped JSON files) from one folder."""
    folder = Path(directory)
    if not folder.is_dir():
        raise ValueError("not a directory")
    selected: list[Path] = []
    skipped: list[Path] = []
    for file in sorted(folder.glob("*.json")):
        try:
            with file.open(encoding="utf-8") as handle:
                data = json.load(handle)
            if is_workflow(data):
                selected.append(file)
            else:
                skipped.append(file)
        except (OSError, UnicodeError, json.JSONDecodeError):
            skipped.append(file)
    return selected, skipped
