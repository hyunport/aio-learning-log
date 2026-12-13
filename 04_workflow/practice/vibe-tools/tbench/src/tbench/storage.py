from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from tbench.redact import redact_headers, redact_obj, redact_text
from tbench.stats import BenchSummary, CallRecord


def tbench_home() -> Path:
    custom = os.environ.get("TBENCH_HOME")
    if custom:
        return Path(custom).expanduser().resolve()
    return Path.home() / ".tbench"


def history_dir() -> Path:
    d = tbench_home() / "history"
    d.mkdir(parents=True, exist_ok=True)
    return d


def profiles_path() -> Path:
    d = tbench_home()
    d.mkdir(parents=True, exist_ok=True)
    return d / "profiles.json"


def compute_body_sha256(body_bytes: bytes | None) -> str:
    if not body_bytes:
        return hashlib.sha256(b"").hexdigest()
    try:
        parsed = json.loads(body_bytes.decode("utf-8"))
        canonical = json.dumps(parsed, ensure_ascii=False, sort_keys=True).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()
    except Exception:
        return hashlib.sha256(body_bytes).hexdigest()


def build_report(
    *,
    url: str,
    method: str,
    body_bytes: bytes | None,
    body_file: str | None,
    n: int,
    concurrency: int,
    warmup: int,
    headers: dict[str, str] | None,
    started_at: str,
    records: list[CallRecord],
    summary: BenchSummary,
) -> dict[str, Any]:
    summary_dict = summary.to_dict()
    raw_report: dict[str, Any] = {
        "url": redact_text(url),
        "method": method.upper(),
        "body_sha256": compute_body_sha256(body_bytes),
        "body_file": str(body_file) if body_file else None,
        "n": n,
        "concurrency": concurrency,
        "warmup": warmup,
        "started_at": started_at,
        "headers": redact_headers(headers),
        "p50": summary_dict["p50"],
        "p95": summary_dict["p95"],
        "max": summary_dict["max"],
        "p50_without_first": summary_dict["p50_without_first"],
        "failures": summary_dict["failures"],
        "error_counts": summary_dict["error_counts"],
        "timings_avg": summary_dict["timings_avg"],
        "summary": summary_dict,
        "runs": [r.to_dict() for r in records],
    }
    return redact_obj(raw_report)


def save_report(
    report: dict[str, Any],
    save_path: str | Path | None = None,
    *,
    record_history: bool = True,
) -> Path:
    sanitized = redact_obj(report)
    payload = json.dumps(sanitized, ensure_ascii=False, indent=2)

    hist_file: Path | None = None
    if record_history:
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        hist_file = history_dir() / f"bench-{stamp}.json"
        hist_file.write_text(payload, encoding="utf-8")

    if save_path is not None:
        out = Path(save_path).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload, encoding="utf-8")
        return out

    assert hist_file is not None
    return hist_file


def append_jsonl_log(log_path: str | Path, rec: CallRecord) -> None:
    out = Path(log_path).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    entry = redact_obj(rec.to_dict())
    with out.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _extract_metric(data: dict[str, Any], key: str) -> float:
    if key in data and isinstance(data[key], (int, float)):
        return float(data[key])
    summary = data.get("summary")
    if isinstance(summary, dict) and key in summary and isinstance(summary[key], (int, float)):
        return float(summary[key])
    return 0.0


def _pct_change(before: float, after: float) -> str:
    if abs(before) < 1e-9:
        if abs(after) < 1e-9:
            return "0.0%"
        return "N/A"
    pct = ((after - before) / before) * 100.0
    sign = "+" if pct > 0 else ""
    return f"{sign}{pct:.1f}%"


def compare_reports(path_a: str | Path, path_b: str | Path) -> tuple[list[str], str]:
    file_a = Path(path_a).expanduser()
    file_b = Path(path_b).expanduser()
    data_a = json.loads(file_a.read_text(encoding="utf-8"))
    data_b = json.loads(file_b.read_text(encoding="utf-8"))

    warnings: list[str] = []
    url_a, url_b = data_a.get("url"), data_b.get("url")
    if url_a != url_b:
        warnings.append(f"경고: URL이 다릅니다 ({url_a} vs {url_b})")

    hash_a, hash_b = data_a.get("body_sha256"), data_b.get("body_sha256")
    if hash_a != hash_b:
        warnings.append(
            f"경고: 요청 본문(body_sha256)이 다릅니다 ({str(hash_a)[:8]} vs {str(hash_b)[:8]}) — 다른 질문으로 잰 결과입니다!"
        )

    n_a, n_b = data_a.get("n"), data_b.get("n")
    if n_a != n_b:
        warnings.append(f"경고: 호출 횟수(N)가 다릅니다 ({n_a} vs {n_b})")

    lines: list[str] = []
    for w in warnings:
        lines.append(f"! {w}")

    header = f"{'항목':<18} {'전 (' + file_a.name + ')':>16} {'후 (' + file_b.name + ')':>16} {'차이':>12} {'변화율':>10}"
    lines.append(header)
    lines.append("-" * len(header))

    metrics = [
        ("p50 (s)", "p50", True),
        ("p95 (s)", "p95", True),
        ("max (s)", "max", True),
        ("실패 수", "failures", False),
    ]
    if data_a.get("p50_without_first") is not None and data_b.get("p50_without_first") is not None:
        metrics.insert(1, ("첫호출제외 p50 (s)", "p50_without_first", True))

    for label, key, is_float in metrics:
        val_a = _extract_metric(data_a, key)
        val_b = _extract_metric(data_b, key)
        diff = val_b - val_a
        pct_str = _pct_change(val_a, val_b)
        if is_float:
            str_a = f"{val_a:.2f}s"
            str_b = f"{val_b:.2f}s"
            sign = "+" if diff > 0 else ""
            str_diff = f"{sign}{diff:.2f}s"
        else:
            str_a = f"{int(val_a)}"
            str_b = f"{int(val_b)}"
            sign = "+" if diff > 0 else ""
            str_diff = f"{sign}{int(diff)}"
        lines.append(f"{label:<18} {str_a:>16} {str_b:>16} {str_diff:>12} {pct_str:>10}")

    return warnings, "\n".join(lines)


def list_history(limit: int = 30) -> list[dict[str, Any]]:
    hdir = history_dir()
    items: list[dict[str, Any]] = []
    for fpath in hdir.glob("*.json"):
        try:
            data = json.loads(fpath.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "url" in data:
                data["_file"] = str(fpath)
                items.append(data)
        except Exception:
            continue
    items.sort(key=lambda d: str(d.get("started_at", "")), reverse=True)
    return items[:limit]


def format_history_table(items: list[dict[str, Any]]) -> str:
    if not items:
        return "저장된 측정 기록이 없습니다."
    header = f"{'시각 (UTC)':<20} {'URL':<38} {'N':>4} {'p50':>8} {'p95':>8} {'max':>8} {'실패':>5}"
    lines = [header, "-" * len(header)]
    for item in items:
        started = str(item.get("started_at", ""))[:19].replace("T", " ")
        url = str(item.get("url", ""))
        if len(url) > 36:
            url = "..." + url[-33:]
        n_val = int(item.get("n", 0))
        p50 = _extract_metric(item, "p50")
        p95 = _extract_metric(item, "p95")
        mx = _extract_metric(item, "max")
        fails = int(_extract_metric(item, "failures"))
        lines.append(
            f"{started:<20} {url:<38} {n_val:>4d} {p50:>7.2f}s {p95:>7.2f}s {mx:>7.2f}s {fails:>5d}"
        )
    return "\n".join(lines)


def evaluate_gate(
    summary: BenchSummary,
    *,
    max_p95: float | None = None,
    max_failures: int | None = None,
) -> tuple[bool, str]:
    """Evaluate --max-p95 and --max-failures criteria. Returns (passed, line)."""
    reasons: list[str] = []
    checks: list[str] = []

    if max_p95 is not None:
        if summary.completed == 0 or (summary.failures == summary.completed and summary.completed > 0):
            reasons.append(f"성공 응답 없음 (실패 {summary.failures}/{summary.total})")
        elif summary.p95 > max_p95:
            reasons.append(f"p95 {summary.p95:.2f}s > {max_p95:.2f}s")
        else:
            checks.append(f"p95 {summary.p95:.2f}s <= {max_p95:.2f}s")

    if max_failures is not None:
        if summary.failures > max_failures:
            reasons.append(f"실패 {summary.failures} > {max_failures}")
        else:
            checks.append(f"실패 {summary.failures} <= {max_failures}")

    if reasons:
        return False, "FAIL (" + ", ".join(reasons) + ")"
    return True, "PASS (" + ", ".join(checks) + ")"


def load_profiles() -> dict[str, dict[str, Any]]:
    pfile = profiles_path()
    if not pfile.exists():
        return {}
    try:
        data = json.loads(pfile.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_profile(
    name: str,
    *,
    url: str,
    body_file: str | None = None,
    n: int = 10,
    warmup: int = 0,
    timeout: float = 30.0,
    concurrency: int = 1,
    method: str = "POST",
    headers: list[str] | None = None,
) -> Path:
    profiles = load_profiles()
    resolved_body: str | None = None
    if body_file:
        resolved_body = str(Path(body_file).expanduser().resolve())

    entry: dict[str, Any] = {
        "url": redact_text(url),
        "body_file": resolved_body,
        "n": n,
        "warmup": warmup,
        "timeout": timeout,
        "concurrency": concurrency,
        "method": method.upper(),
        "headers": [redact_text(h) for h in (headers or [])],
    }
    profiles[name] = redact_obj(entry)
    pfile = profiles_path()
    pfile.write_text(json.dumps(profiles, ensure_ascii=False, indent=2), encoding="utf-8")
    return pfile
