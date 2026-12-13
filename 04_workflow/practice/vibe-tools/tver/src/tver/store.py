"""Local Git-backed workflow history."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import os
import re
import subprocess

from .engine import clean, serialize, summary
from .extras import assert_no_secrets


@dataclass(frozen=True)
class Version:
    rev: str
    date: str
    message: str


def repo_path(explicit: str | None = None) -> Path:
    return Path(explicit or os.environ.get("TVER_REPO") or Path.home() / ".tver" / "store").expanduser().resolve()


def safe_name(name: str) -> str:
    base = Path(name).name.lower()
    stem = re.sub(r"[^a-z0-9._-]+", "-", base).strip(".-")
    if not stem or stem in {".", ".."}:
        raise ValueError("invalid workflow name")
    return stem if stem.endswith(".json") else stem + ".json"


class Store:
    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser().resolve()

    def _git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(["git", "-C", str(self.path), *args], text=True, capture_output=True)
        if check and result.returncode:
            raise ValueError(result.stderr.strip() or "git operation failed")
        return result

    def init(self) -> None:
        self.path.mkdir(parents=True, exist_ok=True)
        if not (self.path / ".git").exists():
            result = subprocess.run(["git", "init", "-q", str(self.path)], text=True, capture_output=True)
            if result.returncode:
                raise ValueError(result.stderr.strip() or "git init failed")

    def versions(self, name: str) -> list[Version]:
        if not (self.path / ".git").exists():
            return []
        if self._git("rev-parse", "--verify", "HEAD", check=False).returncode:
            return []
        result = self._git("log", "--format=%h%x09%aI%x09%s", "--", safe_name(name))
        return [Version(*line.split("\t", 2)) for line in result.stdout.splitlines() if line]

    def get(self, rev: str, name: str) -> dict:
        if not re.fullmatch(r"[0-9a-fA-F]{4,40}", rev):
            raise ValueError("revision must be a git commit hash")
        result = self._git("show", f"{rev}:{safe_name(name)}")
        return clean(json.loads(result.stdout))

    def save(self, workflow: dict, name: str) -> tuple[bool, str]:
        assert_no_secrets(workflow)
        self.init()
        filename = safe_name(name)
        target = self.path / filename
        content = serialize(workflow)
        if target.exists() and target.read_text(encoding="utf-8") == content:
            return False, "no change"
        versions = self.versions(filename)
        prior = self.get(versions[0].rev, filename) if versions else {"nodes": [], "connections": {}}
        from .operations import compare_with_renames

        changes = compare_with_renames(prior, workflow)
        target.write_text(content, encoding="utf-8")
        self._git("add", "--", filename)
        message = f"{filename}: {summary(changes)}"
        self._git("-c", "user.name=tver", "-c", "user.email=tver@local", "commit", "-q", "-m", message, "--", filename)
        rev = self._git("rev-parse", "--short", "HEAD").stdout.strip()
        return True, f"saved {rev} · {summary(changes)}"
