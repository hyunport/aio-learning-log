"""Execute HTTP requests without invoking a shell."""

import asyncio
import json
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Response:
    output: str
    error: str
    returncode: int


def extract_json(output: str) -> str | None:
    text = output
    if "\n\nHTTP status:" in text:
        text = text.rsplit("\n\nHTTP status:", 1)[0]

    for sep in ("\r\n\r\n", "\n\n"):
        if sep in text:
            parts = text.split(sep)
            for i in range(1, len(parts)):
                candidate = sep.join(parts[i:]).strip()
                try:
                    data = json.loads(candidate)
                    return json.dumps(data, indent=2, ensure_ascii=False)
                except Exception:
                    continue

    try:
        data = json.loads(text.strip())
        return json.dumps(data, indent=2, ensure_ascii=False)
    except Exception:
        pass

    first_brace = min([pos for pos in (text.find("{"), text.find("[")) if pos != -1], default=-1)
    last_brace = max(text.rfind("}"), text.rfind("]"))
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        snippet = text[first_brace:last_brace + 1].strip()
        try:
            data = json.loads(snippet)
            return json.dumps(data, indent=2, ensure_ascii=False)
        except Exception:
            pass

    return None


async def request(url: str, method: str, body: str, send_json: bool) -> Response:
    url = url.strip()
    try:
        parsed = urlsplit(url)
        valid_url = parsed.scheme in {"http", "https"} and bool(parsed.hostname)
        parsed.port
    except ValueError:
        valid_url = False
    if not valid_url:
        raise ValueError("Enter a valid http:// or https:// URL.")
    if method not in {"GET", "POST", "PUT", "DELETE"}:
        raise ValueError("Unsupported HTTP method.")
    if send_json and body.strip():
        try:
            json.loads(body)
        except ValueError as exc:
            raise ValueError(f"Invalid JSON: {exc}") from exc

    args = [
        "curl", "--disable", "--silent", "--show-error", "--include",
        "--globoff", "--proto", "=http,https", "--connect-timeout", "10",
        "--max-time", "60", "--request", method,
        "--write-out", "\n\nHTTP status: %{http_code}\nTotal time: %{time_total}s\n",
    ]
    if send_json:
        args.extend(["--header", "Content-Type: application/json"])
    payload = body.encode("utf-8") if body else None
    if payload is not None:
        args.extend(["--data-binary", "@-"])
    args.extend(["--url", url])
    try:
        process = await asyncio.create_subprocess_exec(
            *args, stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError as exc:
        raise ValueError("curl was not found. Install curl and try again.") from exc
    try:
        stdout, stderr = await asyncio.wait_for(process.communicate(payload), timeout=65)
    except (asyncio.CancelledError, TimeoutError):
        if process.returncode is None:
            process.kill()
        await process.communicate()
        raise
    return Response(
        stdout.decode("utf-8", errors="replace"),
        stderr.decode("utf-8", errors="replace"),
        process.returncode if process.returncode is not None else -1,
    )
