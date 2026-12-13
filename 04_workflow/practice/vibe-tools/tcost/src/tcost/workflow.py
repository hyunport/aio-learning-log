"""Workflow LLM step extraction, model comparison, budget calculation, and folder classification."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Sequence

from tcost import prices as prices_mod
from tcost import tokens as tokens_mod
from tcost import usage as usage_mod

_MODEL_RE = re.compile(r"""model\s*:\s*['"]([^'"]+)['"]""")
_MAX_COMP_RE = re.compile(r"""max_completion_tokens\s*:\s*(\d+)""")
_MAX_TOK_RE = re.compile(r"""max_tokens\s*:\s*(\d+)""")
_SYS_DQ_RE = re.compile(
    r"""role\s*:\s*['"]system['"]\s*,\s*content\s*:\s*("(?:[^"\\]|\\.)*")""",
    re.DOTALL,
)
_SYS_SQ_RE = re.compile(
    r"""role\s*:\s*['"]system['"]\s*,\s*content\s*:\s*'((?:[^'\\]|\\.)*)'""",
    re.DOTALL,
)


def is_workflow_data(data: Any) -> bool:
    """Return True if parsed JSON is an n8n workflow (has nodes list and connections dict)."""
    return (
        isinstance(data, dict)
        and isinstance(data.get("nodes"), list)
        and isinstance(data.get("connections"), dict)
    )


def _extract_system_from_json_body(jb: str) -> tuple[str | None, str | None, int | None]:
    """Extract (model, system_prompt, max_completion_tokens) from n8n HTTP Request jsonBody."""
    raw = jb.strip()
    if raw.startswith("="):
        raw = raw[1:].strip()

    # Try direct JSON first
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            model = str(parsed.get("model")) if parsed.get("model") else None
            max_tok = parsed.get("max_completion_tokens") or parsed.get("max_tokens")
            max_tok_int = int(max_tok) if isinstance(max_tok, (int, float)) else None
            sys_parts: list[str] = []
            for msg in parsed.get("messages") or []:
                if isinstance(msg, dict) and msg.get("role") == "system":
                    sys_parts.append(str(msg.get("content") or ""))
            return model, "\n".join(sys_parts), max_tok_int
    except Exception:
        pass

    model_m = _MODEL_RE.search(jb)
    model = model_m.group(1) if model_m else None

    max_m = _MAX_COMP_RE.search(jb) or _MAX_TOK_RE.search(jb)
    max_tok_int = int(max_m.group(1)) if max_m else None

    dq_m = _SYS_DQ_RE.search(jb)
    if dq_m:
        try:
            return model, str(json.loads(dq_m.group(1))), max_tok_int
        except Exception:
            return model, dq_m.group(1)[1:-1], max_tok_int

    sq_m = _SYS_SQ_RE.search(jb)
    if sq_m:
        inner = sq_m.group(1).replace("\\'", "'")
        return model, inner, max_tok_int

    return model, None, max_tok_int


def inspect_workflow(
    path: str | Path,
    prices: dict[str, Any] | None = None,
    out_tokens: int = 0,
    strict_models: bool = False,
) -> list[dict[str, Any]]:
    """Extract LLM steps from an n8n workflow JSON file."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Workflow file not found: {file_path}")
    data = json.loads(file_path.read_text(encoding="utf-8"))
    if not is_workflow_data(data):
        raise ValueError(f"Not a valid workflow JSON (missing nodes/connections): {file_path}")

    price_table = prices if prices is not None else prices_mod.load()
    known_models = price_table.get("models") or {}

    steps: list[dict[str, Any]] = []
    for node in data.get("nodes", []):
        if not isinstance(node, dict):
            continue
        node_name = str(node.get("name") or "unnamed")
        node_type = str(node.get("type") or "")
        params = node.get("parameters") or {}
        if not isinstance(params, dict):
            continue

        url = str(params.get("url") or "")
        json_body = str(params.get("jsonBody") or "")

        model: str | None = None
        sys_prompt: str | None = None
        max_out: int | None = None

        if "chat/completions" in url or (
            "httpRequest" in node_type and "messages" in json_body
        ):
            model, sys_prompt, max_out = _extract_system_from_json_body(json_body)
        elif "langchain.agent" in node_type:
            opts = params.get("options") or {}
            sys_prompt = str(
                (opts.get("systemMessage") if isinstance(opts, dict) else "")
                or params.get("text")
                or ""
            )
            model = str(params.get("model") or "gpt-4.1-mini")
        else:
            continue

        sys_text = sys_prompt or ""
        in_tok = tokens_mod.count(sys_text)
        assumed_out = out_tokens if out_tokens > 0 else 0

        if model and strict_models and model not in known_models:
            raise prices_mod.UnknownModelError(model, list(known_models.keys()))

        model_costs: dict[str, dict[str, float]] = {}
        for m_name in known_models:
            c1 = prices_mod.cost(m_name, in_tok, assumed_out, price_table)
            model_costs[m_name] = {
                "cost_1_usd": c1,
                "cost_1000_usd": round(c1 * 1000, 8),
            }

        node_model = model or "unknown"
        node_model_known = node_model in known_models
        node_cost_1 = (
            prices_mod.cost(node_model, in_tok, assumed_out, price_table)
            if node_model_known
            else None
        )
        node_cost_1000 = round(node_cost_1 * 1000, 8) if node_cost_1 is not None else None

        steps.append(
            {
                "file": file_path.name,
                "path": str(file_path),
                "node": node_name,
                "label": f"{file_path.name} · {node_name}",
                "model": node_model,
                "model_known": node_model_known,
                "tokens": in_tok,
                "out_tokens": assumed_out,
                "max_completion_tokens": max_out,
                "cost_1_usd": node_cost_1,
                "cost_1000_usd": node_cost_1000,
                "model_costs": model_costs,
                "note": "고정 지시문(system prompt)만 계산 (질문·FAQ는 실행 시 추가)",
            }
        )
    return steps


def compare_models(
    in_tokens: int,
    model_a: str,
    model_b: str,
    out_tokens: int = 0,
    prices: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compare costs of two models side-by-side and calculate percentage savings."""
    price_table = prices if prices is not None else prices_mod.load()
    cost_a = prices_mod.cost(model_a, in_tokens, out_tokens, price_table)
    cost_b = prices_mod.cost(model_b, in_tokens, out_tokens, price_table)

    if cost_a <= cost_b:
        cheaper, expensive = model_a, model_b
        cheaper_cost, expensive_cost = cost_a, cost_b
    else:
        cheaper, expensive = model_b, model_a
        cheaper_cost, expensive_cost = cost_b, cost_a

    saving_1 = round(expensive_cost - cheaper_cost, 8)
    saving_1000 = round(saving_1 * 1000, 8)
    pct = round((saving_1 / expensive_cost) * 100, 2) if expensive_cost > 0 else 0.0
    summary_text = (
        f"{cheaper} is {pct:.1f}% cheaper than {expensive}"
        if saving_1 > 0
        else f"{model_a} and {model_b} have the same cost (0.0% cheaper)"
    )

    return {
        "in_tokens": in_tokens,
        "out_tokens": out_tokens,
        "model_a": model_a,
        "model_b": model_b,
        "cost_a_1_usd": cost_a,
        "cost_a_1000_usd": round(cost_a * 1000, 8),
        "cost_b_1_usd": cost_b,
        "cost_b_1000_usd": round(cost_b * 1000, 8),
        "cheaper_model": cheaper,
        "expensive_model": expensive,
        "saving_1_usd": saving_1,
        "saving_1000_usd": saving_1000,
        "percent_cheaper": pct,
        "summary": summary_text,
    }


def calculate_budget(
    budget_usd: float,
    in_tokens: int,
    out_tokens: int = 0,
    prices: dict[str, Any] | None = None,
    models_filter: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Calculate how many calls per day each model can make within a daily budget."""
    if budget_usd < 0:
        raise ValueError("Budget must be non-negative")
    price_table = prices if prices is not None else prices_mod.load()
    rows = prices_mod.estimate_all(
        in_tokens=in_tokens,
        out_tokens=out_tokens,
        prices=price_table,
        models_filter=models_filter,
    )
    result: list[dict[str, Any]] = []
    for row in rows:
        c1 = row["cost_1_usd"]
        calls_per_day = int(budget_usd // c1) if c1 > 0 else 0
        result.append(
            {
                **row,
                "budget_usd": budget_usd,
                "calls_per_day": calls_per_day,
            }
        )
    return result


def classify_file(path: str | Path) -> str:
    """Classify a single file into 'prompt', 'workflow', 'report', or 'skipped' (R11)."""
    p = Path(path)
    if not p.is_file():
        return "skipped"
    suffix = p.suffix.lower()
    if suffix in (".txt", ".prompt"):
        return "prompt"
    if suffix == ".json":
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return "skipped"
        if is_workflow_data(data):
            return "workflow"
        if usage_mod.is_report_data(data):
            return "report"
        return "skipped"
    return "skipped"


def scan_paths(
    paths: Sequence[str | Path],
    prices: dict[str, Any] | None = None,
    out_tokens: int = 0,
) -> dict[str, Any]:
    """Scan files and folders, classifying into prompt items, workflows, reports, and skipped."""
    price_table = prices if prices is not None else prices_mod.load()
    known_models = list((price_table.get("models") or {}).keys())

    candidate_files: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if not p.exists():
            raise FileNotFoundError(f"Path not found: {p}")
        if p.is_file():
            candidate_files.append(p)
        elif p.is_dir():
            for child in sorted(p.iterdir()):
                if child.is_file() and not child.name.startswith("."):
                    candidate_files.append(child)

    prompt_files: list[str] = []
    workflow_files: list[str] = []
    report_files: list[str] = []
    skipped_files: list[str] = []
    prompt_items: list[dict[str, Any]] = []

    for f in candidate_files:
        kind = classify_file(f)
        if kind == "prompt":
            prompt_files.append(str(f))
            in_tok = tokens_mod.count_file(f)
            model_costs: dict[str, dict[str, float]] = {}
            for m_name in known_models:
                c1 = prices_mod.cost(m_name, in_tok, out_tokens, price_table)
                model_costs[m_name] = {
                    "cost_1_usd": c1,
                    "cost_1000_usd": round(c1 * 1000, 8),
                }
            prompt_items.append(
                {
                    "file": f.name,
                    "path": str(f),
                    "node": "-",
                    "label": f.name,
                    "model": "-",
                    "model_known": True,
                    "tokens": in_tok,
                    "out_tokens": out_tokens,
                    "max_completion_tokens": None,
                    "cost_1_usd": None,
                    "cost_1000_usd": None,
                    "model_costs": model_costs,
                }
            )
        elif kind == "workflow":
            workflow_files.append(str(f))
            steps = inspect_workflow(f, prices=price_table, out_tokens=out_tokens)
            prompt_items.extend(steps)
        elif kind == "report":
            report_files.append(str(f))
        else:
            skipped_files.append(str(f))

    usage_summary = (
        usage_mod.collect_usage(report_files, prices=price_table, per_day=1000, days=22)
        if report_files
        else {
            "reports": 0,
            "requests": 0,
            "calls": 0,
            "skipped": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "cost_usd": 0.0,
            "avg_usd": 0.0,
            "per_day": 1000,
            "days": 22,
            "projected_month_usd": 0.0,
            "by_model": {},
            "by_user": {},
            "by_hour": {},
            "hour_bars": {},
        }
    )

    compare_items: list[dict[str, Any]] = []
    if len(known_models) >= 2:
        m_a, m_b = known_models[0], known_models[1]
        for item in prompt_items:
            comp = compare_models(
                in_tokens=item["tokens"],
                model_a=m_a,
                model_b=m_b,
                out_tokens=out_tokens,
                prices=price_table,
            )
            compare_items.append({"label": item["label"], **comp})

    return {
        "prompt_files": prompt_files,
        "workflow_files": workflow_files,
        "report_files": report_files,
        "skipped_files": skipped_files,
        "skipped_count": len(skipped_files),
        "prompt_items": prompt_items,
        "usage": usage_summary,
        "compare_items": compare_items,
    }
