import asyncio

import pytest

import tman.clipboard as module
from tman.clipboard import SystemClipboard


class Process:
    def __init__(self, *, code=0, timeout=False, wait_forever=False):
        self.returncode = None
        self.code = code
        self.timeout = timeout
        self.wait_forever = wait_forever
        self.killed = False
        self.waited = False
        self.payload = None
        self.communicating = asyncio.Event()

    async def communicate(self, payload):
        self.payload = payload
        self.communicating.set()
        if self.timeout:
            raise asyncio.TimeoutError
        if self.wait_forever:
            await asyncio.Event().wait()
        self.returncode = self.code
        return b"", b""

    def kill(self):
        self.killed = True
        self.returncode = -9

    async def wait(self):
        self.waited = True
        return self.returncode


def install_process(monkeypatch, process):
    calls = []

    async def spawn(*args, **kwargs):
        calls.append((args, kwargs))
        return process

    monkeypatch.setattr(module.shutil, "which", lambda _: "/usr/bin/pbcopy")
    monkeypatch.setattr(module.asyncio, "create_subprocess_exec", spawn)
    return calls


@pytest.mark.asyncio
async def test_pbcopy_exact_utf8_payload_without_shell(monkeypatch):
    process = Process()
    calls = install_process(monkeypatch, process)
    fallback = []
    adapter = SystemClipboard(platform="darwin", terminal_copy=lambda text: fallback.append(text))
    result = await adapter.copy("tar --file '한글.tar'\n")
    assert result.is_ok
    assert process.payload == "tar --file '한글.tar'\n".encode()
    assert calls[0][0] == ("/usr/bin/pbcopy",)
    assert "shell" not in calls[0][1]
    assert fallback == []
    assert adapter.last_method == "pbcopy"


@pytest.mark.parametrize("code,timeout", [(1, False), (0, True)])
@pytest.mark.asyncio
async def test_pbcopy_failure_or_timeout_falls_back(monkeypatch, code, timeout):
    process = Process(code=code, timeout=timeout)
    install_process(monkeypatch, process)
    requests = []

    def terminal(text):
        requests.append(text)
        return True

    adapter = SystemClipboard(platform="darwin", terminal_copy=terminal)
    assert (await adapter.copy("git status")).is_ok
    assert requests == ["git status"]
    assert adapter.last_method == "terminal"
    if timeout:
        assert process.killed and process.waited


@pytest.mark.asyncio
async def test_missing_pbcopy_and_terminal_failure(monkeypatch):
    monkeypatch.setattr(module.shutil, "which", lambda _: None)
    adapter = SystemClipboard(platform="darwin", terminal_copy=lambda _: False)
    result = await adapter.copy("literal")
    assert result.error.code == "COPY_FAILED"
    assert adapter.last_method is None


@pytest.mark.asyncio
async def test_async_terminal_acknowledgement():
    async def terminal(text):
        return text == "exact"

    adapter = SystemClipboard(platform="linux", terminal_copy=terminal)
    assert (await adapter.copy("exact")).is_ok
    assert adapter.last_method == "terminal"


@pytest.mark.asyncio
async def test_silent_terminal_callback_is_not_success():
    assert (await SystemClipboard(platform="linux", terminal_copy=lambda _: None).copy("x")).is_error


@pytest.mark.asyncio
async def test_terminal_error_does_not_leak_exception():
    def terminal(_):
        raise RuntimeError("secret fixture marker")

    result = await SystemClipboard(platform="linux", terminal_copy=terminal).copy("x")
    assert result.is_error
    assert "secret" not in result.error.message


@pytest.mark.asyncio
async def test_pbcopy_cancellation_reaps_child(monkeypatch):
    process = Process(wait_forever=True)
    install_process(monkeypatch, process)
    adapter = SystemClipboard(platform="darwin")
    task = asyncio.create_task(adapter.copy("x"))
    await process.communicating.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert process.killed and process.waited


@pytest.mark.asyncio
async def test_pbcopy_launch_failure_uses_terminal(monkeypatch):
    monkeypatch.setattr(module.shutil, "which", lambda _: "/usr/bin/pbcopy")

    async def spawn(*args, **kwargs):
        raise OSError("not installed")

    monkeypatch.setattr(module.asyncio, "create_subprocess_exec", spawn)
    assert (await SystemClipboard(platform="darwin", terminal_copy=lambda _: True).copy("x")).is_ok
