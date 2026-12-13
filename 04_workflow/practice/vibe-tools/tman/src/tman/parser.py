"""Pure tldr parsing and safe, source-preserving command presentation."""
from __future__ import annotations

import hashlib
import re

from .contracts import (
    CommandSpan, CommandText, Failure, Result, SourceInfo,
    TextUnit, TldrExample, TldrPage,
)

_COMMAND = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+\-]*\Z", re.ASCII)
# Keep duplicate tokens in their original order for translation validation.
_PROTECTED = re.compile(
    r"`+[^`\n]+`+|\{\{.*?\}\}|https?://[^\s<>`]+|"
    r"(?<!\w)(?:--?[A-Za-z][A-Za-z0-9_-]*)(?:=[^\s,;]+)?|"
    r"(?<!\w)(?:~?/|\./|\.\./)[^\s<>`]+|"
    r"(?<!\w)[A-Za-z0-9_.-]+/(?:[A-Za-z0-9_.~/-]+)|"
    r"(?<![\w.])[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)+"
)
_URL = re.compile(r"https?://[^\s<>]+")
_LINK_LINE = re.compile(
    r"^(?:more information|more info|see also|더 (?:많은 )?정보|더 보기|추가 정보)\s*:", re.I
)


def stable_id(*parts: str) -> str:
    digest = hashlib.sha256()
    for part in parts:
        data = part.encode("utf-8")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def normalize_command(value: str) -> Result[str]:
    if not isinstance(value, str):
        return Result.failure(Failure("INVALID_COMMAND", "올바른 명령어 이름을 입력해 주세요."))
    if any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in value):
        return Result.failure(Failure("INVALID_COMMAND", "명령어 이름에 제어 문자를 사용할 수 없습니다."))
    command = value.strip()
    if command == ".." or not _COMMAND.fullmatch(command):
        return Result.failure(Failure("INVALID_COMMAND", "경로나 셸 명령이 아닌 명령어 이름을 입력해 주세요."))
    return Result.success(command.lower())


def protected_tokens(text: str) -> tuple[str, ...]:
    return tuple(match.group(0) for match in _PROTECTED.finditer(text))


def _mnemonics(text: str) -> str:
    # g[z]ipped, [a]ll: do not strip real command optional-argument brackets.
    return re.sub(r"(?<![\w`])([A-Za-z]*)\[([A-Za-z])\]([A-Za-z]+)", r"\1\2\3", text)


def _plain_terminal_text(text: str) -> str:
    text = re.sub(r"\x1b(?:\]|P|\^|_).*?(?:\x07|\x1b\\|$)", "", text, flags=re.S)
    text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]|\x9b[0-?]*[ -/]*[@-~]", "", text)
    text = re.sub(r"\x1b[ -/]*[@-Z\\-_]", "", text)
    return "".join(c for c in text if ord(c) >= 32 and not 127 <= ord(c) <= 159)


def render_command(raw: str) -> CommandText:
    """Preserve raw; render placeholders separately from Rich/terminal markup."""
    safe = _plain_terminal_text(raw)
    if safe.startswith("$ "):
        safe = safe[2:]
    pieces: list[str] = []
    placeholders: list[tuple[int, int]] = []
    placeholder_kinds: list[str] = []
    cursor = 0
    for match in re.finditer(r"\{\{(.*?)\}\}", safe):
        pieces.append(safe[cursor:match.start()])
        value = match.group(1)
        long_options = re.findall(r"(?<![\w-])--[A-Za-z][A-Za-z0-9_-]*", value)
        if "|" in value and long_options:
            value = long_options[-1]
        start = sum(map(len, pieces))
        pieces.append(value)
        placeholders.append((start, start + len(value)))
        placeholder_kinds.append("option" if "|" in match.group(1) and long_options else "placeholder")
        cursor = match.end()
    pieces.append(safe[cursor:])
    display = "".join(pieces)
    spans: list[CommandSpan] = []
    # Placeholder ranges take precedence over token-level styles.
    marks: list[tuple[int, int, str]] = [(a, b, kind) for (a, b), kind in zip(placeholders, placeholder_kinds) if a < b]
    first_token = True
    for match in re.finditer(r"\S+", display):
        a, b = match.span()
        kind = "command" if first_token else ("option" if match.group().startswith("-") else "text")
        first_token = False
        boundaries = sorted({a, b} | {x for p in placeholders for x in p if a < x < b})
        for start, end in zip(boundaries, boundaries[1:]):
            if not any(p <= start and end <= q for p, q in placeholders):
                marks.append((start, end, kind))
    for start, end, kind in sorted(marks):
        spans.append(CommandSpan(start, end, kind))  # type: ignore[arg-type]
    return CommandText(raw, display, display, tuple(spans))


def parse_tldr(markdown: str, *, source: SourceInfo) -> Result[TldrPage]:
    if not isinstance(markdown, str) or not markdown.strip():
        return Result.failure(Failure("INVALID_RESPONSE", "tldr 문서 내용이 비어 있습니다."))
    if source.language not in ("ko", "en") or source.platform not in ("common", "osx", "linux"):
        return Result.failure(Failure("INVALID_RESPONSE", "tldr 문서 출처가 올바르지 않습니다."))
    title = next((m.group(1).strip() for line in markdown.splitlines()
                  if (m := re.match(r"^#\s+(.+?)\s*$", line))), "")
    normalized = normalize_command(title)
    if normalized.error is not None:
        return Result.failure(Failure("INVALID_RESPONSE", "tldr 문서 제목이 올바르지 않습니다."))
    document_id = stable_id("tldr", normalized.value or "", source.language, source.platform, source.url, markdown)
    descriptions: list[TextUnit] = []
    examples: list[TldrExample] = []
    urls: list[str] = []
    current_description: str | None = None
    fenced = False
    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if stripped.startswith("> "):
            body = stripped[2:].strip()
            if _LINK_LINE.match(body):
                urls.extend(m.group(0).rstrip(".,;)>") for m in _URL.finditer(body))
                continue
            body = _mnemonics(body)
            identifier = f"{document_id}:desc:{len(descriptions)}"
            descriptions.append(TextUnit(identifier, "tldr_description", body, protected_tokens(body)))
        elif stripped.startswith("- "):
            current_description = _mnemonics(stripped[2:].removesuffix(":").strip())
        elif stripped.startswith("`") and stripped.endswith("`") and current_description is not None:
            # Exactly the matching outer backtick delimiter is presentation syntax.
            match = re.fullmatch(r"(`+)(.*?)\1", stripped)
            if match:
                identifier = f"{document_id}:example:{len(examples)}"
                unit = TextUnit(identifier + ":title", "tldr_example_title", current_description,
                                protected_tokens(current_description))
                examples.append(TldrExample(identifier, unit, render_command(match.group(2))))
                current_description = None
    return Result.success(TldrPage(
        document_id, normalized.value or "", source, tuple(descriptions),
        tuple(dict.fromkeys(urls)), tuple(examples), markdown,
    ))
