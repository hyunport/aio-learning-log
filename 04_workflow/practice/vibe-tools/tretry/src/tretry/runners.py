"""Command process runners."""

from __future__ import annotations

import subprocess
import urllib.error
import urllib.request

from .retry import Outcome


def command(argv: list[str], timeout: float | None = None) -> Outcome:
    try:
        completed = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        out = _text(exc.stdout)
        return Outcome(False, True, f"timeout {timeout:g}s" if timeout is not None else "timeout", output=out)
    except (FileNotFoundError, PermissionError, OSError) as exc:
        return Outcome(False, False, str(exc))
    output = completed.stdout
    if completed.returncode == 0:
        return Outcome(True, True, output=output)
    return Outcome(False, True, f"exit {completed.returncode}", status=completed.returncode, output=output)


def fallback(cmd: str):
    def run() -> Outcome:
        try:
            completed = subprocess.run(cmd, shell=True, capture_output=True, text=True, check=False)
        except (OSError, subprocess.SubprocessError) as exc:
            return Outcome(False, False, str(exc))
        return Outcome(completed.returncode == 0, False, "" if completed.returncode == 0 else f"exit {completed.returncode}", status=completed.returncode, output=completed.stdout)
    return run


def http(method: str, url: str, body: bytes | None = None, headers: dict[str, str] | None = None, timeout: float | None = 10) -> Outcome:
    request = urllib.request.Request(url, data=body, headers=headers or {}, method=method.upper())
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = response.status
            output = response.read().decode("utf-8", errors="replace")
            return Outcome(200 <= status < 300, True, "" if 200 <= status < 300 else f"HTTP {status}", status=status, output=output)
    except urllib.error.HTTPError as exc:
        try:
            output = exc.read().decode("utf-8", errors="replace")
        except OSError:
            output = ""
        retryable = exc.code in (408, 425, 429) or 500 <= exc.code <= 599
        retry_after = None
        if retryable and exc.headers:
            raw = exc.headers.get("Retry-After", "")
            try:
                retry_after = max(0.0, float(raw))
            except ValueError:
                pass
        return Outcome(False, retryable, f"HTTP {exc.code}", status=exc.code, retry_after=retry_after, output=output)
    except (TimeoutError, urllib.error.URLError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        if isinstance(reason, TimeoutError):
            message = f"timeout {timeout:g}s" if timeout is not None else "timeout"
        else:
            message = str(reason)
        return Outcome(False, True, message)


def _text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    return value.decode(errors="replace") if isinstance(value, bytes) else value
