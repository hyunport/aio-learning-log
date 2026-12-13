"""Local man execution and conservative section-aware document parsing."""
from __future__ import annotations

import asyncio
import os
import re
import shutil
import subprocess

from .contracts import Failure, ManBlock, ManDocument, Result, TextUnit
from .parser import normalize_command, protected_tokens, stable_id

SECTION_LABELS = {
    "NAME": "이름", "SYNOPSIS": "사용법", "DESCRIPTION": "설명",
    "OPTIONS": "옵션", "EXAMPLES": "예제", "EXAMPLE": "예제",
    "SEE ALSO": "관련 문서", "FILES": "파일", "ENVIRONMENT": "환경 변수",
    "EXIT STATUS": "종료 상태", "RETURN VALUES": "반환 값", "DIAGNOSTICS": "진단",
    "ERRORS": "오류", "BUGS": "버그", "REPORTING BUGS": "버그 보고",
    "NOTES": "참고", "AUTHORS": "작성자", "AUTHOR": "작성자",
    "HISTORY": "이력", "COPYRIGHT": "저작권", "STANDARDS": "표준",
}
_NO_TRANSLATION = {"SYNOPSIS": "synopsis", "SEE ALSO": "see_also", "EXAMPLES": "code", "EXAMPLE": "code"}
_ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x9b[0-?]*[ -/]*[@-~]")
_STRING_CONTROL = re.compile(r"\x1b(?:\]|P|\^|_).*?(?:\x07|\x1b\\)", re.S)
_PAGE_HEADER = re.compile(r"^\s*[\w.+-]+\([0-9][^)]*\).+\([0-9][^)]*\)\s*$")
_OPTION = re.compile(r"^--?[A-Za-z0-9?][A-Za-z0-9_-]*")


def _heading(line: str) -> str | None:
    value = line.strip()
    if len(line) - len(line.lstrip()) <= 3 and re.fullmatch(r"[A-Z][A-Z0-9 /&()_-]*", value):
        return value
    return None


def clean_man_text(raw: str) -> str:
    text = _STRING_CONTROL.sub("", raw)
    text = _ANSI.sub("", text)
    text = re.sub(r"\x1b[ -/]*[@-Z\\-_]", "", text)
    # Repeated overstrikes and both underline orders are handled without losing letters.
    previous = None
    while previous != text and "\b" in text:
        previous = text
        text = re.sub(r"([^\n])\x08([^\n])", lambda m: m[1] if m[2] == "_" else m[2], text)
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\f", "\n")
    text = "".join(c for c in text if c in "\n\t" or (ord(c) >= 32 and not 127 <= ord(c) <= 159))
    lines = text.expandtabs(8).splitlines()
    out: list[str] = []
    section = ""
    for line in lines:
        heading = _heading(line)
        if heading:
            section = heading
        if out and section not in _NO_TRANSLATION:
            prior = out[-1]
            # Hard-hyphen typography is inherently ambiguous. Preserve common
            # semantic compounds and options; remove discretionary prose breaks.
            match = re.search(r"(?<![\w/-])([a-z]{3,})([-\u00ad])$", prior)
            continuation = re.match(r"^\s+([a-z][a-z-]*)(.*)$", line)
            if match and continuation and len(prior) - len(prior.lstrip()) == len(line) - len(line.lstrip()):
                left, right = match[1], continuation[1]
                keep = left in {"well", "non", "read", "write", "command", "multi", "user", "case", "built"} or right in {"known", "only", "line", "level", "based", "sensitive"}
                joiner = "-" if keep and match[2] == "-" else ""
                out[-1] = prior[:match.start(2)] + joiner + line.lstrip()
                continue
        out.append(line.rstrip())
    return "\n".join(out).strip("\n")


def _split_option(content: str) -> tuple[str, str | None]:
    pieces = re.split(r"\s{2,}", content, maxsplit=1)
    if len(pieces) == 2:
        return pieces[0], pieces[1]
    # Single-space inline descriptions; uppercase argument names remain flags.
    pattern = r"(--?[\w?][\w-]*(?:[ =](?:[A-Z][A-Z0-9_]+|<[^>]+>))?(?:,\s*--?[\w?][\w-]*(?:[ =](?:[A-Z][A-Z0-9_]+|<[^>]+>))?)*)\s+(.+)"
    match = re.fullmatch(pattern, content)
    return (match[1], match[2]) if match else (content, None)


def parse_man(command: str, cleaned_text: str) -> Result[ManDocument]:
    normalized = normalize_command(command)
    if normalized.error is not None:
        return Result.failure(normalized.error)
    if not isinstance(cleaned_text, str) or not cleaned_text.strip():
        return Result.failure(Failure("INVALID_RESPONSE", "man 문서 내용이 비어 있습니다."))
    command = normalized.value or ""
    document_id = stable_id("man", command, cleaned_text)
    blocks: list[ManBlock] = []
    units: list[TextUnit] = []
    section = ""
    lines = cleaned_text.splitlines()
    indents = [len(line) - len(line.lstrip()) for line in lines if line.strip() and not _heading(line) and not _PAGE_HEADER.match(line)]
    base_indent = min((n for n in indents if n > 0), default=0)
    pending: list[str] = []
    pending_indent = ""
    pending_kind = "paragraph"
    pending_option = False
    option_indent: int | None = None

    def emit(kind: str, body: str, indent: str = "", *, translatable: bool = False, option: bool = False) -> None:
        identifier = f"{document_id}:block:{len(blocks)}"
        unit = None
        ordinal = None
        if translatable and re.search(r"[A-Za-z가-힣]", body):
            ordinal = len(units)
            unit = TextUnit(identifier, "man_option" if option else "man_prose", body, protected_tokens(body))
            units.append(unit)
        label = f"{body} · {SECTION_LABELS[body]}" if kind == "heading" and body in SECTION_LABELS else (body if kind == "heading" else None)
        blocks.append(ManBlock(identifier, kind, section, body, indent, label, unit, ordinal))  # type: ignore[arg-type]

    def flush() -> None:
        if pending:
            emit(pending_kind, "\n".join(pending), pending_indent,
                 translatable=pending_kind == "paragraph", option=pending_option)
            pending.clear()

    for line in lines:
        if _PAGE_HEADER.match(line):
            flush()
            continue
        if not line.strip():
            flush()
            emit("blank", "")
            continue
        heading = _heading(line)
        if heading:
            flush()
            section, option_indent = heading, None
            emit("heading", heading, line[:len(line) - len(line.lstrip())])
            continue
        indent = line[:len(line) - len(line.lstrip())]
        content = line[len(indent):]
        if section in _NO_TRANSLATION:
            kind = _NO_TRANSLATION[section]
        elif _OPTION.match(content):
            flush()
            flags, description = _split_option(content)
            emit("option", flags, indent)
            option_indent = len(indent)
            if description:
                emit("paragraph", description, indent + "    ", translatable=True, option=True)
            continue
        else:
            is_code = (
                content.startswith(("$ ", "# ", ">>> ", "./", "#!/"))
                or content.startswith(command + " ") and bool(re.search(r"\s--?\w|\s[\[<]", content))
                or len(indent) >= base_indent + 4 and option_indent is None
            )
            kind = "code" if is_code else "paragraph"
            if option_indent is not None and len(indent) <= option_indent:
                option_indent = None
        if pending and (pending_kind != kind or pending_indent != indent):
            flush()
        pending_kind, pending_indent = kind, indent
        pending_option = option_indent is not None
        pending.append(content)
    flush()
    return Result.success(ManDocument(document_id, command, cleaned_text, tuple(blocks), tuple(units)))


class SubprocessManRunner:
    async def run(self, command: str, *, timeout: float = 5.0) -> Result[str]:
        normalized = normalize_command(command)
        if normalized.error is not None:
            return Result.failure(normalized.error)
        return await asyncio.to_thread(self._run, normalized.value or "", timeout)

    @staticmethod
    def _run(command: str, timeout: float) -> Result[str]:
        executable = shutil.which("man")
        if executable is None:
            return Result.failure(Failure("MAN_UNAVAILABLE", "시스템에 man 명령어가 없습니다."))
        env = {key: value for key, value in os.environ.items()
               if key in {"PATH", "LANG", "LC_ALL", "LC_CTYPE", "MANPATH", "HOME", "TMPDIR"}}
        env.update(PAGER="cat", MANPAGER="cat", TERM="dumb")
        try:
            result = subprocess.run([executable, command], capture_output=True, text=True,
                                    errors="replace", env=env, timeout=timeout, check=False)
        except subprocess.TimeoutExpired:
            return Result.failure(Failure("TIMEOUT", "man 페이지 조회 시간이 초과되었습니다.", True))
        except OSError:
            return Result.failure(Failure("MAN_FAILED", "man 페이지를 읽지 못했습니다."))
        if result.returncode != 0:
            return Result.failure(Failure(
                "NOT_FOUND" if result.returncode in (1, 16) else "MAN_FAILED",
                "이 컴퓨터에 man 설명서가 없어요." if result.returncode in (1, 16) else "man 페이지 조회가 실패했습니다.",
            ))
        text = clean_man_text(result.stdout)
        if not text.strip():
            return Result.failure(Failure("INVALID_RESPONSE", "man 문서 내용이 비어 있습니다."))
        return Result.success(text)
