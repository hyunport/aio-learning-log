"""Nonblocking clipboard adapter. No command text is ever executed."""

from __future__ import annotations

import asyncio
import inspect
import shutil
import sys
from collections.abc import Awaitable, Callable

from .contracts import Failure, Result

TerminalCopy = Callable[[str], bool | Awaitable[bool]]


class SystemClipboard:
    """Prefer pbcopy on macOS; otherwise ask an active terminal to send OSC 52.

    The terminal callback must return True only after accepting the write.
    OSC 52 has no portable acknowledgement from the system clipboard, so a
    terminal success means delivery of a request, not verified clipboard contents.
    """

    def __init__(self, *, terminal_copy: TerminalCopy | None = None,
                 timeout: float = 2.0, platform: str | None = None) -> None:
        self.terminal_copy = terminal_copy
        self.timeout = timeout
        self.platform = sys.platform if platform is None else platform
        self.last_method: str | None = None

    async def copy(self, text: str) -> Result[None]:
        self.last_method = None
        if self.platform == "darwin":
            executable = shutil.which("pbcopy")
            if executable and await self._pbcopy(executable, text):
                self.last_method = "pbcopy"
                return Result.success()

        if self.terminal_copy is not None:
            try:
                result = self.terminal_copy(text)
                if inspect.isawaitable(result):
                    result = await asyncio.wait_for(result, self.timeout)
                if result is True:
                    self.last_method = "terminal"
                    return Result.success()
            except Exception:
                # Exceptions and command contents must not leak into notices.
                pass
        return Result.failure(Failure(
            "COPY_FAILED", "클립보드에 복사하지 못했어요. 터미널의 복사 기능을 확인해 주세요.",
            retryable=True,
        ))

    async def _pbcopy(self, executable: str, text: str) -> bool:
        process: asyncio.subprocess.Process | None = None
        try:
            process = await asyncio.create_subprocess_exec(
                executable, stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
            )
            await asyncio.wait_for(process.communicate(text.encode("utf-8")), self.timeout)
            return process.returncode == 0
        except asyncio.CancelledError:
            if process is not None:
                await self._stop(process)
            raise
        except (OSError, asyncio.TimeoutError):
            if process is not None:
                await self._stop(process)
            return False

    @staticmethod
    async def _stop(process: asyncio.subprocess.Process) -> None:
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
        await process.wait()


async def copy_to_clipboard(text: str, *, terminal_copy: TerminalCopy | None = None,
                            timeout: float = 2.0) -> Result[None]:
    """One-shot ClipboardPort-compatible convenience function."""
    return await SystemClipboard(terminal_copy=terminal_copy, timeout=timeout).copy(text)
