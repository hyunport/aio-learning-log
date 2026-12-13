from __future__ import annotations

import datetime as dt
import json
import socket
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from tbench.stats import CallRecord, BenchSummary, summarize


def load_body_bytes(body_file: str | Path | None) -> bytes | None:
    if body_file is None:
        return None
    path = Path(body_file).expanduser()
    raw = path.read_text(encoding="utf-8")
    # Validate JSON if the file ends with .json or starts with { / [
    stripped = raw.strip()
    if path.suffix.lower() == ".json" or stripped.startswith(("{", "[")):
        parsed = json.loads(raw)
        return json.dumps(parsed, ensure_ascii=False).encode("utf-8")
    return raw.encode("utf-8")


def extract_timings(payload: Any) -> dict[str, float] | None:
    if not isinstance(payload, dict):
        return None
    raw = payload.get("timings")
    if not isinstance(raw, dict):
        return None
    out: dict[str, float] = {}
    for k, v in raw.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            out[str(k)] = float(v)
    return out or None


def _is_timeout_error(err: BaseException) -> bool:
    if isinstance(err, (TimeoutError, socket.timeout)):
        return True
    if isinstance(err, urllib.error.URLError):
        reason = getattr(err, "reason", None)
        if isinstance(reason, (TimeoutError, socket.timeout)):
            return True
        if reason and "timed out" in str(reason).lower():
            return True
    return "timed out" in str(err).lower()


def call_once(
    url: str,
    *,
    method: str = "POST",
    body_bytes: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
    i: int = 1,
    mark_first_call: bool = False,
) -> CallRecord:
    req_headers: dict[str, str] = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)

    data = body_bytes if body_bytes is not None else (b"{}" if method.upper() == "POST" else None)
    request = urllib.request.Request(
        url,
        data=data,
        headers=req_headers,
        method=method.upper(),
    )

    status = 0
    error_kind: str | None = None
    raw_body = b""

    start = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = int(response.status)
            raw_body = response.read()
    except urllib.error.HTTPError as http_err:
        status = int(http_err.code)
        try:
            raw_body = http_err.read()
        except Exception:
            raw_body = b""
        if 500 <= status < 600:
            error_kind = "http_5xx"
        elif 400 <= status < 500:
            error_kind = "http_4xx"
        else:
            error_kind = f"http_{status}"
    except Exception as exc:
        status = 0
        if _is_timeout_error(exc):
            error_kind = "timeout"
        else:
            error_kind = "connect"
    elapsed = time.perf_counter() - start
    timestamp = dt.datetime.now(dt.timezone.utc).isoformat()

    if error_kind is None and status >= 500:
        error_kind = "http_5xx"
    elif error_kind is None and 400 <= status < 500:
        error_kind = "http_4xx"

    payload: Any = None
    if raw_body:
        try:
            payload = json.loads(raw_body.decode("utf-8", errors="replace"))
        except Exception:
            payload = None

    timings = extract_timings(payload)

    notes: list[str] = []
    if mark_first_call:
        notes.append("first call")
    if error_kind is not None:
        notes.append(error_kind)
    note = " · ".join(notes)

    return CallRecord(
        i=i,
        status=status,
        seconds=elapsed,
        error_kind=error_kind,
        note=note,
        timings=timings,
        timestamp=timestamp,
    )


def run_benchmark(
    url: str,
    *,
    n: int = 10,
    method: str = "POST",
    body_bytes: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
    warmup: int = 0,
    concurrency: int = 1,
    on_record: Callable[[CallRecord, list[CallRecord]], None] | None = None,
    should_stop: Callable[[], bool] | None = None,
) -> tuple[list[CallRecord], BenchSummary]:
    """Run warmup calls (excluded from stats) followed by N benchmark calls."""
    if n < 1:
        raise ValueError("n must be >= 1")
    if warmup < 0:
        raise ValueError("warmup must be >= 0")
    if concurrency < 1:
        raise ValueError("concurrency must be >= 1")

    for w in range(warmup):
        if should_stop and should_stop():
            break
        call_once(
            url,
            method=method,
            body_bytes=body_bytes,
            headers=headers,
            timeout=timeout,
            i=-(w + 1),
            mark_first_call=False,
        )

    records: list[CallRecord] = []

    if concurrency == 1:
        for idx in range(1, n + 1):
            if should_stop and should_stop():
                break
            rec = call_once(
                url,
                method=method,
                body_bytes=body_bytes,
                headers=headers,
                timeout=timeout,
                i=idx,
                mark_first_call=(idx == 1),
            )
            records.append(rec)
            if on_record:
                on_record(rec, records)
    else:
        with ThreadPoolExecutor(max_workers=concurrency) as pool:
            futures = {
                pool.submit(
                    call_once,
                    url,
                    method=method,
                    body_bytes=body_bytes,
                    headers=headers,
                    timeout=timeout,
                    i=idx,
                    mark_first_call=(idx == 1),
                ): idx
                for idx in range(1, n + 1)
            }
            for fut in as_completed(futures):
                if should_stop and should_stop():
                    break
                rec = fut.result()
                records.append(rec)
                records.sort(key=lambda r: r.i)
                if on_record:
                    on_record(rec, records)

    records.sort(key=lambda r: r.i)
    summary = summarize(records, target_n=n)
    return records, summary
