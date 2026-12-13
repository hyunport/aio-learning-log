from pathlib import Path
import subprocess

import pytest

from tscan.git import GitError, hook_path, install_hook, scan_staged, uninstall_hook


def git(folder: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=folder, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def test_staged_reads_index_not_worktree(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q")
    key = "sk-" + "test-" + "a" * 20
    target = tmp_path / "example.txt"
    target.write_text(key)
    git(tmp_path, "add", "example.txt")
    target.write_text("safe now")
    report = scan_staged(tmp_path)
    assert len(report.findings) == 1
    assert report.findings[0].path == "example.txt"
    assert key not in repr(report)


def test_staged_compares_untracked_env_without_reporting_it(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q")
    value = "abc" + "123def456"
    (tmp_path / ".env").write_text("TOKEN=" + value)
    (tmp_path / "copy.txt").write_text("TOKEN=" + value)
    git(tmp_path, "add", "copy.txt")
    report = scan_staged(tmp_path)
    assert [(item.kind, item.path) for item in report.findings] == [("env_value", "copy.txt")]
    assert value not in repr(report)


def test_hook_preserves_existing_and_removes_only_own(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q")
    hook = hook_path(tmp_path)
    hook.write_text("#!/bin/sh\nexit 0\n")
    with pytest.raises(GitError):
        install_hook(tmp_path)
    assert hook.read_text() == "#!/bin/sh\nexit 0\n"
    with pytest.raises(GitError):
        uninstall_hook(tmp_path)
    hook.unlink()
    install_hook(tmp_path)
    assert hook.stat().st_mode & 0o111
    uninstall_hook(tmp_path)
    assert not hook.exists()
