"""Detection and masking. Public results never contain matched source text."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import os
import re


MAX_BYTES = 1_000_000
SKIP_DIRS = {".git", "node_modules", ".venv"}


@dataclass(frozen=True)
class Finding:
    kind: str
    path: str
    line: int
    masked: str


@dataclass
class ScanReport:
    findings: list[Finding] = field(default_factory=list)
    scanned: int = 0
    skipped: int = 0


# Tight numeric boundaries prevent matches inside dates and order numbers.
PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("openai_key", re.compile(r"(?<![A-Za-z0-9_-])sk-[A-Za-z0-9_-]{20,}(?![A-Za-z0-9_-])")),
    ("rrn", re.compile(r"(?<!\d)\d{6}-[1-4]\d{6}(?!\d)")),
    ("phone", re.compile(r"(?<!\d)01(?:0|1|[6-9])[- ]?\d{3,4}[- ]?\d{4}(?!\d)")),
    ("email", re.compile(r"(?<![\w.+-])[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?![\w.-])")),
)


def mask(value: str, kind: str) -> str:
    if kind == "phone":
        digits = re.sub(r"\D", "", value)
        return digits[:3] + "-****-" + digits[-4:]
    if kind == "email":
        local, domain = value.split("@", 1)
        return local[:1] + "***@" + domain[:1] + "***"
    if kind == "rrn":
        return value[:2] + "****-*******"
    return value[:3] + "…****…" + value[-2:]


def _matches(line: str, env_values: tuple[str, ...] = ()) -> list[tuple[int, int, str, str]]:
    matches: list[tuple[int, int, str, str]] = []
    for kind, pattern in PATTERNS:
        for match in pattern.finditer(line):
            matches.append((match.start(), match.end(), kind, mask(match.group(), kind)))
    for value in env_values:
        start = 0
        while (index := line.find(value, start)) != -1:
            matches.append((index, index + len(value), "env_value", mask(value, "env_value")))
            start = index + len(value)
    # Keep the longest match at a location, so masking can never expose a substring.
    matches.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    return matches


def redact_line(line: str, env_values: tuple[str, ...] = ()) -> str:
    output: list[str] = []
    cursor = 0
    for start, end, _kind, masked in _matches(line, env_values):
        if start < cursor:
            continue
        output.extend((line[cursor:start], masked))
        cursor = end
    output.append(line[cursor:])
    return "".join(output)


def scan_text(text: str, path: str, env_values: tuple[str, ...] = ()) -> list[Finding]:
    findings: list[Finding] = []
    for number, line in enumerate(text.splitlines(), 1):
        for _start, _end, kind, masked in _matches(line, env_values):
            findings.append(Finding(kind, path, number, masked))
    return findings


def env_values_from_text(text: str) -> tuple[str, ...]:
    values: set[str] = set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        _name, value = line.split("=", 1)
        value = value.strip().strip("\"'")
        if len(value) >= 6:
            values.add(value)
    return tuple(sorted(values, key=len, reverse=True))


def folder_env_values(folder: Path) -> tuple[str, ...]:
    values: set[str] = set()
    for root, dirs, files in os.walk(folder):
        dirs[:] = [name for name in dirs if name not in SKIP_DIRS]
        for name in files:
            if name == ".env":
                content = _read_text(Path(root) / name)
                if content is not None:
                    values.update(env_values_from_text(content))
    return tuple(sorted(values, key=len, reverse=True))


def _read_text(path: Path) -> str | None:
    try:
        if not path.is_file() or path.is_symlink() or path.stat().st_size > MAX_BYTES:
            return None
        raw = path.read_bytes()
        if b"\x00" in raw:
            return None
        return raw.decode("utf-8")
    except (OSError, UnicodeError):
        return None


def scan_folder(folder: Path) -> ScanReport:
    if not folder.is_dir():
        raise ValueError("Scan target must be a readable folder")
    paths: list[Path] = []
    skipped = 0
    for root, dirs, files in os.walk(folder):
        skipped += sum(name in SKIP_DIRS for name in dirs)
        dirs[:] = [name for name in dirs if name not in SKIP_DIRS]
        for name in files:
            paths.append(Path(root) / name)
    report = ScanReport(skipped=skipped)
    values = folder_env_values(folder)
    for path in paths:
        content = _read_text(path)
        if content is None:
            report.skipped += 1
            continue
        report.scanned += 1
        relative = path.relative_to(folder).as_posix()
        report.findings.extend(scan_text(content, relative, () if path.name == ".env" else values))
    return report


def preview(folder: Path, finding: Finding, env_values: tuple[str, ...] = (), context: int = 2) -> list[str]:
    path = folder / finding.path
    content = _read_text(path)
    if content is None:
        return []
    lines = content.splitlines()
    first = max(1, finding.line - context)
    last = min(len(lines), finding.line + context)
    return [f"{number:>4}  {redact_line(lines[number - 1], env_values)}" for number in range(first, last + 1)]
