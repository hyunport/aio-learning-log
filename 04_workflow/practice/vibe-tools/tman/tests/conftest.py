import sys
from pathlib import Path
from datetime import datetime, timezone
import socket
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from tman.contracts import Failure, HttpResponse, Result, SourceInfo


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Real network access is forbidden in tests")
    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)


class FakeHTTP:
    def __init__(self, responses=None, default=None):
        self.responses = dict(responses or {})
        self.default = default if default is not None else Result.success(HttpResponse(404, "", ()))
        self.calls = []
        self.closed = False

    async def get(self, url, *, timeout):
        self.calls.append((url, timeout))
        return self.responses.get(url, self.default)

    async def aclose(self):
        self.closed = True


class Clock:
    def __init__(self):
        self.now = datetime(2026, 10, 22, tzinfo=timezone.utc)

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def source():
    return SourceInfo("en", "common", "https://example.test/tar.md")


@pytest.fixture
def markdown():
    return """# tar

> Archiving utility using g[z]ipped files.
> More information: <https://www.gnu.org/software/tar/>.

- Create an archive with `--output`:

`tar {{[-o|--output]}} {{경로/파일.tar}} {{file1 file2}}`

- Extract an archive:
`tar xf {{source.tar}}`
"""
