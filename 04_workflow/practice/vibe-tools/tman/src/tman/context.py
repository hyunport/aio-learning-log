"""Read-only, conservative VSCode workspace-state adapters."""

from __future__ import annotations

import asyncio
from collections import deque
from contextlib import closing
import json
import math
import os
from pathlib import Path
import sqlite3
from urllib.parse import unquote, urlsplit

from .contracts import Failure, Result, SafeContext
from .privacy import blocked_file, safe_context

_EDITOR_KEYS = ("editorpart.state", "memento/workbench.parts.editor")


def _resource_path(resource) -> Path | None:
    if isinstance(resource, dict):
        if resource.get("scheme") != "file" or resource.get("authority", "") not in ("", "localhost"):
            return None
        path = resource.get("path")
    elif isinstance(resource, str):
        uri = urlsplit(resource)
        if uri.scheme != "file" or uri.netloc not in ("", "localhost") or uri.query or uri.fragment:
            return None
        path = unquote(uri.path)
    else:
        return None
    if not isinstance(path, str) or "\0" in path or not Path(path).is_absolute():
        return None
    return Path(path)


def _selection_line(value) -> float | int:
    if isinstance(value, dict):
        for key in ("startLineNumber", "lineNumber", "line"):
            if key in value:
                number = value[key]
                if isinstance(number, bool):
                    raise ValueError
                number = float(number)
                if not math.isfinite(number):
                    raise ValueError
                return number
        for key in ("selection", "options", "viewState", "cursorState", "modelState"):
            if key in value:
                return _selection_line(value[key])
    if isinstance(value, list) and value:
        return _selection_line(value[0])
    return 1


def _decode_editor(value) -> tuple[Path, int] | None:
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, dict):
        return None
    if "value" in value:
        return _decode_editor(value["value"])
    resource = value.get("resource", value.get("resourceJSON"))
    path = _resource_path(resource)
    if path is None:
        return None
    return path, max(1, int(_selection_line(value)))


def _active_editor(state: dict) -> tuple[Path, int] | None:
    # Some versions persist an explicit active editor. Never infer activity from
    # an arbitrary history entry or simply take the first open editor.
    if "activeEditor" in state and isinstance(state["activeEditor"], (str, dict)):
        return _decode_editor(state["activeEditor"])
    active_id = state.get("activeGroup")
    groups = []

    def visit(node):
        if not isinstance(node, dict):
            return
        if isinstance(node.get("editors"), list):
            groups.append(node)
        if isinstance(node.get("data"), dict):
            visit(node["data"])
        for child in node.get("children", []):
            visit(child)
        if isinstance(node.get("root"), dict):
            visit(node["root"])

    for group in state.get("groups", []):
        visit(group)
    visit(state.get("serializedGrid", {}))
    active = [group for group in groups if group.get("id") == active_id and active_id is not None]
    if len(active) != 1:
        return None
    group = active[0]
    index = group.get("activeEditor")
    if type(index) is not int:
        mru = group.get("mru", [])
        index = mru[0] if mru else None
    editors = group["editors"]
    if type(index) is not int or not 0 <= index < len(editors):
        return None
    return _decode_editor(editors[index])


class ContextReader:
    def __init__(self, storage_root: Path | None = None) -> None:
        self.storage_root = storage_root

    async def collect(self, goal: str) -> Result[SafeContext]:
        # Sanitization precedes any I/O, including fallback and failure paths.
        try:
            fallback = safe_context(goal=goal)
        except Exception:
            return Result.failure(Failure("CONTEXT_REDACTED", "목표를 안전하게 처리할 수 없습니다"))
        try:
            return await asyncio.to_thread(self._collect, fallback)
        except asyncio.CancelledError:
            raise
        except Exception:
            return Result.success(fallback, warnings=(Failure("CONTEXT_UNAVAILABLE", "파일 맥락 없이 진행합니다"),))

    def _collect(self, fallback: SafeContext) -> Result[SafeContext]:
        root = self.storage_root or Path.home() / "Library/Application Support/Code/User/workspaceStorage"
        databases = sorted(root.glob("*/state.vscdb"))
        if len(databases) != 1:
            return Result.success(fallback, warnings=(Failure("CONTEXT_UNAVAILABLE", "현재 작업 파일을 확정할 수 없습니다"),))
        database = databases[0].resolve(strict=True)
        if not database.is_relative_to(root.resolve(strict=True)):
            return Result.success(fallback, warnings=(Failure("CONTEXT_UNAVAILABLE", "작업 공간 밖의 DB는 읽지 않습니다"),))
        candidates = []
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=0.1)) as connection:
            connection.execute("PRAGMA query_only=ON")
            rows = connection.execute(
                "SELECT key, value FROM ItemTable WHERE key IN (?, ?)", _EDITOR_KEYS).fetchall()
            for _, value in rows:
                if not isinstance(value, (str, bytes)) or len(value) > 2_000_000:
                    continue
                state = json.loads(value)
                if isinstance(state, dict):
                    candidate = _active_editor(state)
                    if candidate is not None:
                        candidates.append(candidate)
        if not candidates or len(set(candidates)) != 1:
            return Result.success(fallback, warnings=(Failure("CONTEXT_UNAVAILABLE", "현재 작업 파일을 확정할 수 없습니다"),))
        path, cursor = candidates[0]
        # Check both the presented name and the resolved target before opening.
        if blocked_file(path):
            return Result.success(fallback, warnings=(Failure("CONTEXT_REDACTED", "민감한 파일의 맥락을 제외했습니다"),))
        resolved = path.resolve(strict=True)
        if blocked_file(resolved) or not resolved.is_file():
            return Result.success(fallback, warnings=(Failure("CONTEXT_REDACTED", "민감한 파일의 맥락을 제외했습니다"),))
        window = deque(maxlen=30)
        tail = deque(maxlen=30)
        start = max(1, cursor - 14)
        end = start + 29
        total = 0
        descriptor = os.open(resolved, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(descriptor, "r", encoding="utf-8", errors="strict") as stream:
            for total, line in enumerate(stream, 1):
                if "\0" in line:
                    raise ValueError("binary file")
                if start <= total <= end:
                    window.append(line.rstrip("\r\n"))
                tail.append(line.rstrip("\r\n"))
        cursor = min(max(1, cursor), max(1, total))
        if not window:
            window = tail
        return Result.success(safe_context(file_path=str(resolved), cursor_line=cursor,
                                          snippet="\n".join(window), goal=fallback.goal))
