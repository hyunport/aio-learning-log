"""같은 로컬 네트워크에서 프로젝트 안내 문서만 공유하는 작은 HTTP 서버."""

from __future__ import annotations

import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse


HOST = "0.0.0.0"
PORT = 9000
PROJECT_ROOT = Path(__file__).resolve().parent
SHARED_DOCUMENTS = {
    "/LOCAL_DATABASE_FILES_GUIDE.md": PROJECT_ROOT / "LOCAL_DATABASE_FILES_GUIDE.md",
    "/LOCAL_DATABASE_MIGRATION_PLAN.md": PROJECT_ROOT / "LOCAL_DATABASE_MIGRATION_PLAN.md",
}


class DocumentHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = unquote(urlparse(self.path).path)

        if path == "/":
            self._send_index()
            return

        document = SHARED_DOCUMENTS.get(path)
        if document is None or not document.is_file():
            self.send_error(404, "공유된 문서가 아닙니다.")
            return

        content = document.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/markdown; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def _send_index(self) -> None:
        items = "".join(
            f'<li><a href="{html.escape(path)}">{html.escape(path.removeprefix("/"))}</a></li>'
            for path in SHARED_DOCUMENTS
        )
        page = f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>로컬 DB 프로젝트 문서</title>
  <style>
    body {{ max-width: 760px; margin: 40px auto; padding: 0 20px;
           font-family: system-ui, sans-serif; line-height: 1.7; }}
    a {{ color: #0969da; overflow-wrap: anywhere; }}
  </style>
</head>
<body>
  <h1>로컬 DB 프로젝트 문서</h1>
  <p>아래 문서만 이 네트워크에 공유됩니다.</p>
  <ul>{items}</ul>
</body>
</html>""".encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(page)

    def log_message(self, format: str, *args: object) -> None:
        print(f"[{self.client_address[0]}] {format % args}")


if __name__ == "__main__":
    print(f"문서 공유 서버 실행: http://localhost:{PORT}")
    print("이 창을 닫거나 Ctrl+C를 누르면 공유가 종료됩니다.")
    ThreadingHTTPServer((HOST, PORT), DocumentHandler).serve_forever()
