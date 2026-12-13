"""Semantic normalization and comparison of n8n workflow exports."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from difflib import unified_diff
from pathlib import Path
import json
from typing import Any


IGNORED = {"id", "position", "webhookId", "versionId", "updatedAt", "createdAt"}
MISSING = object()


@dataclass(frozen=True)
class Change:
    op: str
    node: str
    category: str
    key: str
    before: Any = None
    after: Any = None
    lines: tuple[str, ...] = ()

    def json(self) -> dict[str, Any]:
        return asdict(self)


def _strip(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _strip(v) for k, v in sorted(value.items()) if k not in IGNORED}
    if isinstance(value, list):
        return [_strip(item) for item in value]
    return value


def is_workflow(value: Any) -> bool:
    return isinstance(value, dict) and isinstance(value.get("nodes"), list) and isinstance(value.get("connections"), dict)


def clean(workflow: dict[str, Any]) -> dict[str, Any]:
    if not is_workflow(workflow):
        raise ValueError("not an n8n workflow (nodes/connections missing)")
    names = [node.get("name") for node in workflow["nodes"]]
    if any(not isinstance(name, str) or not name for name in names) or len(names) != len(set(names)):
        raise ValueError("node names must be nonempty and unique")
    nodes = sorted((_strip(node) for node in workflow["nodes"]), key=lambda node: node["name"])
    connections: dict[str, Any] = {}
    for source, kinds in sorted(workflow["connections"].items()):
        connections[source] = {}
        for kind, branches in sorted(kinds.items()):
            connections[source][kind] = [
                sorted((_strip(target) for target in branch), key=lambda target: json.dumps(target, sort_keys=True))
                for branch in branches
            ]
    return {"name": workflow.get("name", ""), "nodes": nodes, "connections": connections}


def load(path: str | Path) -> dict[str, Any]:
    with Path(path).open(encoding="utf-8") as handle:
        return clean(json.load(handle))


def serialize(workflow: dict[str, Any]) -> str:
    return json.dumps(clean(workflow), ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def _flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    if isinstance(value, dict):
        if not value:
            return {prefix: {}}
        result: dict[str, Any] = {}
        for key, item in value.items():
            result.update(_flatten(item, f"{prefix}.{key}" if prefix else key))
        return result
    if isinstance(value, list):
        if not value:
            return {prefix: []}
        result = {}
        for index, item in enumerate(value):
            result.update(_flatten(item, f"{prefix}[{index}]"))
        return result
    return {prefix: value}


def category(node: dict[str, Any], key: str) -> str:
    node_type = node.get("type", "").lower()
    leaf = key.rsplit(".", 1)[-1]
    if ("chatmodel" in node_type or "lmchat" in node_type) and key.startswith("parameters.model"):
        return "model"
    if ("agent" in node_type and leaf in {"systemMessage", "text"}) or ("code" in node_type and leaf == "jsCode"):
        return "prompt"
    return "flow"


def _line_diff(before: Any, after: Any) -> tuple[str, ...]:
    a = "" if before is None else str(before)
    b = "" if after is None else str(after)
    if max(len(a), len(b)) <= 80 and "\n" not in a + b:
        return ()
    return tuple(line for line in unified_diff(a.splitlines(), b.splitlines(), lineterm="") if line.startswith(("+", "-")) and not line.startswith(("+++", "---")))


def _links(workflow: dict[str, Any]) -> set[tuple[str, str, str, int, int]]:
    result = set()
    for source, kinds in workflow["connections"].items():
        for kind, branches in kinds.items():
            for output_index, targets in enumerate(branches):
                for target in targets:
                    result.add((source, kind, target["node"], output_index, target.get("index", 0)))
    return result


def compare(old: dict[str, Any], new: dict[str, Any]) -> list[Change]:
    old, new = clean(old), clean(new)
    a = {node["name"]: node for node in old["nodes"]}
    b = {node["name"]: node for node in new["nodes"]}
    changes: list[Change] = []
    for name in sorted(b.keys() - a.keys()):
        changes.append(Change("+", name, "flow", "node", after=b[name]))
    for name in sorted(a.keys() - b.keys()):
        changes.append(Change("-", name, "flow", "node", before=a[name]))
    for name in sorted(a.keys() & b.keys()):
        before, after = _flatten(a[name]), _flatten(b[name])
        for key in sorted(before.keys() | after.keys()):
            x, y = before.get(key, MISSING), after.get(key, MISSING)
            if x == y:
                continue
            x = None if x is MISSING else x
            y = None if y is MISSING else y
            changes.append(Change("~", name, category(b[name], key), key, x, y, _line_diff(x, y)))
    for link in sorted(_links(new) - _links(old)):
        changes.append(Change("+", link[0], "flow", "link", after=link))
    for link in sorted(_links(old) - _links(new)):
        changes.append(Change("-", link[0], "flow", "link", before=link))
    return changes


def summary(changes: list[Change]) -> str:
    counts = {kind: sum(change.category == kind for change in changes) for kind in ("model", "prompt", "flow")}
    return f"{len(changes)} change(s) · model {counts['model']} · prompt {counts['prompt']} · flow {counts['flow']}"


def format_change(change: Change) -> str:
    if change.key == "node":
        node = change.after if change.op == "+" else change.before
        return f"{change.op} node '{change.node}' ({node.get('type', '?').split('.')[-1]})"
    if change.key == "link":
        source, kind, target, *_ = change.after if change.op == "+" else change.before
        return f"{change.op} link {source} → {target} ({kind})"
    label = f"{change.op} '{change.node}' [{change.category}] {change.key}"
    if change.lines:
        return label + ":\n" + "\n".join("    " + line for line in change.lines)
    return f"{label}: {change.before!s} → {change.after!s}"
