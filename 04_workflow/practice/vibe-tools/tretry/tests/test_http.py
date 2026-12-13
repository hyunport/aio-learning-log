import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tretry.cli import main
from tretry.retry import Outcome, Policy, run_with_retry
from tretry.runners import http


class Server(ThreadingHTTPServer):
    daemon_threads = True


def serve(handler):
    server = Server(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def test_http_retry_after_and_status_classification():
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.path)
            if len(seen) == 1:
                self.send_response(429)
                self.send_header("Retry-After", "3")
                self.end_headers()
            else:
                self.send_response(201)
                self.end_headers()
                self.wfile.write(b"created")

        def log_message(self, *_):
            pass

    server = serve(Handler)
    try:
        url = f"http://127.0.0.1:{server.server_port}/thing"
        waits = []
        result = run_with_retry(lambda _: http("GET", url), Policy(3, 0, 5), sleep=waits.append, clock=lambda: 0)
        assert result.ok and len(result.attempts) == 2 and waits == [3]
        assert result.output == "created"
    finally:
        server.shutdown()
        server.server_close()


def test_http_400_is_not_retryable_and_retry_after_is_capped():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(400 if self.path == "/bad" else 429)
            if self.path == "/wait":
                self.send_header("Retry-After", "100")
            self.end_headers()

        def log_message(self, *_):
            pass

    server = serve(Handler)
    try:
        root = f"http://127.0.0.1:{server.server_port}"
        assert not http("GET", root + "/bad").retryable
        waits = []
        run_with_retry(lambda _: http("GET", root + "/wait"), Policy(2, 1, 5), sleep=waits.append, clock=lambda: 0)
        assert waits == [5]
    finally:
        server.shutdown()
        server.server_close()


def test_http_cli_idempotency_key_stays_constant(tmp_path, capsys):
    seen_headers = []
    seen_bodies = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen_headers.append(self.headers.get("Idempotency-Key"))
            seen_bodies.append(json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)))))
            self.send_response(500 if len(seen_headers) < 3 else 201)
            self.end_headers()

        def log_message(self, *_):
            pass

    server = serve(Handler)
    try:
        url = f"http://127.0.0.1:{server.server_port}/tickets"
        log = str(tmp_path / "http.jsonl")
        code = main(["--tries", "3", "--backoff", "0", "--log", log, "http", "POST", url,
                     "--body", '{"title":"test"}', "--idem-key", "fixed-key", "--body-key", "key"])
        capsys.readouterr()
        assert code == 0
        assert seen_headers == ["fixed-key"] * 3
        assert [body["key"] for body in seen_bodies] == ["fixed-key"] * 3
        rows = [json.loads(line) for line in (tmp_path / "http.jsonl").read_text().splitlines()]
        assert len(rows) == 3 and [row["attempt"] for row in rows] == [1, 2, 3]
        assert rows[-1]["final"] is True
    finally:
        server.shutdown()
        server.server_close()


def test_http_timeout_and_closed_port_are_retryable():
    class SlowHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            import time
            time.sleep(0.4)
            self.send_response(200)
            self.end_headers()

        def log_message(self, *_):
            pass

    server = serve(SlowHandler)
    try:
        outcome = http("GET", f"http://127.0.0.1:{server.server_port}/slow", timeout=0.1)
        assert not outcome.ok and outcome.retryable
    finally:
        server.shutdown()
        server.server_close()
    refused = http("GET", "http://127.0.0.1:1/not-open", timeout=0.1)
    assert not refused.ok and refused.retryable


def test_http_400_does_not_retry_or_run_fallback(tmp_path, capsys):
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            calls.append(self.path)
            self.send_response(400)
            self.end_headers()

        def log_message(self, *_):
            pass

    server = serve(Handler)
    try:
        url = f"http://127.0.0.1:{server.server_port}/bad"
        code = main(["--log", str(tmp_path / "400.jsonl"), "--fallback", "echo cached", "http", "POST", url, "--body", "{}"])
        captured = capsys.readouterr()
        assert code == 3 and len(calls) == 1 and captured.out == ""
    finally:
        server.shutdown()
        server.server_close()


def test_http_log_redacts_url_secrets_and_never_records_headers(tmp_path, capsys):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()

        def log_message(self, *_):
            pass

    server = serve(Handler)
    try:
        log = tmp_path / "redacted.jsonl"
        url = f"http://127.0.0.1:{server.server_port}/?api_key=secret123"
        assert main(["--log", str(log), "http", "GET", url, "--header", "Authorization: Bearer sk-abc"]) == 0
        capsys.readouterr()
        data = log.read_text()
        assert "api_key=***" in data
        assert "secret123" not in data and "sk-abc" not in data and "Bearer" not in data
    finally:
        server.shutdown()
        server.server_close()
