"""Transport and local fixture access for tops."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


READ_ONLY = frozenset(
    {
        "/webhook/my-ops-facts",
        "/webhook/my-ops-ask",
        "/webhook/my-ops-brief",
        "/webhook/my-ops-eval",
        "/audit/list",
    }
)


class ReadError(Exception):
    """Raised when a source cannot be read or does not return valid JSON."""


class UnsafePathError(ValueError):
    """Raised when a request is outside the read-only endpoint allowlist."""


class UsageError(ValueError):
    """Raised when an input file or requested operation is invalid."""


def post(base: str, path: str, body: dict) -> object:
    """POST JSON to an explicitly allowed read-only endpoint."""
    request_path = urlsplit(path).path
    if request_path not in READ_ONLY or path != request_path:
        raise UnsafePathError(f"Endpoint is not read-only: {path}")
    url = f"{base.rstrip('/')}{request_path}"
    request = Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=5) as response:
            payload = response.read()
    except HTTPError as error:
        # n8n often puts actionable error details in a JSON HTTP error body.
        payload = error.read()
    except (URLError, TimeoutError, OSError) as error:
        raise ReadError(str(error)) from error
    try:
        return json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ReadError(f"Response is not valid JSON: {error}") from error


def facts(
    n8n: str | None,
    file: str | Path | None,
    from_date: str | None = None,
    to_date: str | None = None,
) -> dict:
    """Read facts from a local response copy or the n8n facts webhook."""
    if file is not None:
        try:
            result = json.loads(Path(file).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ReadError(f"Cannot read facts file: {error}") from error
    else:
        if not n8n:
            raise ValueError("Set --n8n or TOPS_N8N, or provide --file")
        body = {}
        if from_date is not None:
            body["from"] = from_date
        if to_date is not None:
            body["to"] = to_date
        result = post(n8n, "/webhook/my-ops-facts", body)

    if not isinstance(result, dict):
        raise ReadError("Facts response must be a JSON object")
    if "health" not in result:
        detail = result.get("error")
        suffix = f": {detail}" if detail else ""
        raise ReadError(f"Facts response has no health field{suffix}")
    if not isinstance(result["health"], dict):
        raise ReadError("Facts health must be a JSON object")
    return result


def ask(n8n: str | None, question: str) -> dict:
    """Send one question to the read-only operations ask workflow."""
    if not n8n:
        raise ValueError("Set --n8n or TOPS_N8N")
    result = post(n8n, "/webhook/my-ops-ask", {"question": question})
    if not isinstance(result, dict):
        raise ReadError("Ask response must be a JSON object")
    if not all(key in result for key in ("area", "router", "refused", "answer")):
        detail = result.get("error")
        suffix = f": {detail}" if detail else ""
        raise ReadError(f"Ask response is missing required fields{suffix}")
    if not isinstance(result["answer"], str):
        raise ReadError("Ask response answer must be text")
    return result


def brief(
    n8n: str | None,
    from_date: str | None = None,
    to_date: str | None = None,
) -> dict:
    """Read the markdown briefing from the n8n brief workflow."""
    if not n8n:
        raise ValueError("Set --n8n or TOPS_N8N")
    body = {}
    if from_date is not None:
        body["from"] = from_date
    if to_date is not None:
        body["to"] = to_date
    result = post(n8n, "/webhook/my-ops-brief", body)
    if not isinstance(result, dict) or not isinstance(result.get("markdown"), str):
        detail = result.get("error") if isinstance(result, dict) else None
        suffix = f": {detail}" if detail else ""
        raise ReadError(f"Brief response has no markdown text{suffix}")
    return result


def load_eval_cases(file: str | Path) -> list[dict]:
    """Load evaluation cases from a JSON file."""
    try:
        source = json.loads(Path(file).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ReadError(f"Cannot read evaluation file: {error}") from error
    cases = source.get("cases") if isinstance(source, dict) else source
    if not isinstance(cases, list):
        raise UsageError("Evaluation file must contain a cases list")
    return cases


def evaluate(n8n: str | None, cases: list[dict], min_score: float | None = None) -> dict:
    """Run cases through the n8n evaluation workflow and return its verdict."""
    if not n8n:
        raise ValueError("Set --n8n or TOPS_N8N")
    body = {"cases": cases}
    if min_score is not None:
        body["min_score"] = min_score
    result = post(n8n, "/webhook/my-ops-eval", body)
    if isinstance(result, dict) and result.get("error"):
        message = str(result["error"])
        if not cases:
            raise UsageError(message)
        raise ReadError(message)
    if not isinstance(result, dict) or not all(
        key in result for key in ("total", "passed", "score", "gate", "failed")
    ):
        raise ReadError("Evaluation response is missing required fields")
    return result


def audit(api: str | None) -> dict:
    """Read audit events from the data API."""
    if not api:
        raise ValueError("Set --api or TOPS_API")
    result = post(api, "/audit/list", {})
    if isinstance(result, dict) and result.get("error"):
        raise ReadError(str(result["error"]))
    if not isinstance(result, dict) or not isinstance(result.get("events"), list):
        raise ReadError("Audit response has no events list")
    return result
