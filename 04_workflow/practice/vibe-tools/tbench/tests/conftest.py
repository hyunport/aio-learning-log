from __future__ import annotations

import json
import socket
import threading
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest


@dataclass
class FakeServerBehavior:
    delay_seconds: float = 0.0
    first_call_delay_seconds: float | None = None
    fail_every_n: int = 0
    fail_status: int = 500
    always_status: int = 200
    timings: dict[str, float] | None = None
    call_count: int = 0
    received_headers: list[dict[str, str]] = field(default_factory=list)
    received_bodies: list[bytes] = field(default_factory=list)
    lock: threading.Lock = field(default_factory=threading.Lock)


class FakeServerHandle:
    def __init__(self, server: ThreadingHTTPServer, behavior: FakeServerBehavior) -> None:
        self.server = server
        self.behavior = behavior
        host, port = server.server_address[:2]
        self.url = f"http://127.0.0.1:{port}/webhook/test"

    def configure(self, **kwargs: Any) -> str:
        with self.behavior.lock:
            self.behavior.call_count = 0
            self.behavior.received_headers.clear()
            self.behavior.received_bodies.clear()
            for k, v in kwargs.items():
                setattr(self.behavior, k, v)
        return self.url


@pytest.fixture
def fake_server() -> Any:
    behavior = FakeServerBehavior()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            self._handle()

        def do_GET(self) -> None:
            self._handle()

        def _handle(self) -> None:
            length = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(length) if length > 0 else b""
            with behavior.lock:
                behavior.call_count += 1
                idx = behavior.call_count
                behavior.received_headers.append({k: v for k, v in self.headers.items()})
                behavior.received_bodies.append(body)
                first_delay = behavior.first_call_delay_seconds
                delay = (
                    first_delay
                    if (idx == 1 and first_delay is not None)
                    else behavior.delay_seconds
                )
                if behavior.fail_every_n > 0 and idx % behavior.fail_every_n == 0:
                    status = behavior.fail_status
                else:
                    status = behavior.always_status
                timings = dict(behavior.timings) if behavior.timings else None

            if delay > 0:
                time.sleep(delay)

            resp_obj: dict[str, Any] = {
                "ok": 200 <= status < 300,
                "call": idx,
                "route": "자동 답변",
            }
            if timings is not None:
                resp_obj["timings"] = timings

            payload = json.dumps(resp_obj, ensure_ascii=False).encode("utf-8")
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            except BrokenPipeError:
                pass

        def log_message(self, format: str, *args: Any) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    handle = FakeServerHandle(server, behavior)
    try:
        yield handle
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)


@pytest.fixture
def closed_port_url() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    _, port = sock.getsockname()
    sock.close()
    return f"http://127.0.0.1:{port}/webhook/closed"
