"""Inspect the Git index and manage only our own pre-commit hook."""

from __future__ import annotations

from pathlib import Path
import subprocess

from .engine import MAX_BYTES, ScanReport, env_values_from_text, folder_env_values, scan_text


HOOK_MARKER = "# managed by tscan v1"
HOOK_TEXT = f"#!/bin/sh\n{HOOK_MARKER}\nexec tscan staged\n"


class GitError(Exception):
    pass


def _git(*args: str, cwd: Path | None = None) -> bytes:
    result = subprocess.run(["git", *args], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False)
    if result.returncode:
        raise GitError("Git operation failed")
    return result.stdout


def repo_root(cwd: Path | None = None) -> Path:
    try:
        return Path(_git("rev-parse", "--show-toplevel", cwd=cwd).decode().strip())
    except (UnicodeError, GitError) as error:
        raise GitError("Not inside a Git repository") from error


def scan_staged(cwd: Path | None = None) -> ScanReport:
    root = repo_root(cwd)
    raw_names = _git("diff", "--cached", "--name-only", "--diff-filter=ACM", "-z", cwd=root)
    names = [name.decode("utf-8", errors="surrogateescape") for name in raw_names.split(b"\x00") if name]
    contents: dict[str, str] = {}
    report = ScanReport()
    for name in names:
        try:
            raw = _git("show", f":{name}", cwd=root)
            if len(raw) > MAX_BYTES or b"\x00" in raw:
                report.skipped += 1
                continue
            contents[name] = raw.decode("utf-8")
        except (UnicodeError, GitError):
            report.skipped += 1
    # A developer's .env is commonly ignored by Git. Read it only as a
    # comparison source; the files being reported still come solely from the index.
    env_values: set[str] = set(folder_env_values(root))
    for name, content in contents.items():
        if Path(name).name == ".env":
            env_values.update(env_values_from_text(content))
    values = tuple(sorted(env_values, key=len, reverse=True))
    for name, content in contents.items():
        report.scanned += 1
        report.findings.extend(scan_text(content, name, () if Path(name).name == ".env" else values))
    return report


def hook_path(cwd: Path | None = None) -> Path:
    root = repo_root(cwd)
    raw = _git("rev-parse", "--git-path", "hooks/pre-commit", cwd=root).decode().strip()
    path = Path(raw)
    return path if path.is_absolute() else root / path


def install_hook(cwd: Path | None = None) -> str:
    path = hook_path(cwd)
    if path.exists():
        if path.read_text() == HOOK_TEXT:
            return "tscan hook already installed"
        raise GitError("Existing pre-commit hook preserved; installation stopped")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(HOOK_TEXT)
    path.chmod(0o755)
    return "tscan hook installed"


def uninstall_hook(cwd: Path | None = None) -> str:
    path = hook_path(cwd)
    if not path.exists():
        return "tscan hook is not installed"
    if path.read_text() != HOOK_TEXT:
        raise GitError("Existing pre-commit hook preserved; removal stopped")
    path.unlink()
    return "tscan hook removed"
