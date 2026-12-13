"""Read-only n8n import, version export, and pure node rename detection."""

from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from typing import Any, Callable

from .engine import Change, clean, compare, is_workflow, serialize
from .store import Store, safe_name


def _export_payload(payload: Any) -> list[dict[str, Any]]:
    """Accept n8n's array export and simple wrapped/single exports."""
    if isinstance(payload, dict) and not is_workflow(payload):
        payload = payload.get("workflows", payload.get("data"))
    if is_workflow(payload):
        payload = [payload]
    if not isinstance(payload, list) or not all(is_workflow(item) for item in payload):
        raise ValueError("n8n export is not a workflow array")
    return payload


def _workflow_filename(workflow: dict[str, Any], used: set[str], force_suffix: bool = False) -> str:
    """Make a safe, stable filename, including for non-Latin names/collisions."""
    title = str(workflow.get("name") or "workflow")
    try:
        candidate = safe_name(title)
    except ValueError:
        candidate = "workflow.json"
    if candidate not in used and not force_suffix:
        used.add(candidate)
        return candidate
    identity = str(workflow.get("id") or json.dumps(clean(workflow), ensure_ascii=False, sort_keys=True))
    suffix = sha256(identity.encode("utf-8")).hexdigest()[:8]
    base = candidate.removesuffix(".json")
    candidate = f"{base}-{suffix}.json"
    counter = 2
    while candidate in used:
        candidate = f"{base}-{suffix}-{counter}.json"
        counter += 1
    used.add(candidate)
    return candidate


def pull_workflows(
    store: Store,
    container: str = "day65-n8n-n8n-1",
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> tuple[int, int]:
    """Export every workflow from n8n and save locally; never import into n8n.

    The only docker command is ``n8n export:workflow`` with stdout output.
    ``runner`` is injectable so tests never invoke Docker.
    """
    result = runner(
        ["docker", "exec", container, "n8n", "export:workflow", "--all", "--output=/dev/stdout"],
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        # Docker/n8n errors may echo environment secrets; keep error generic.
        raise ValueError("n8n read-only export failed")
    try:
        payload, end = json.JSONDecoder().raw_decode(result.stdout.lstrip())
        trailing = result.stdout.lstrip()[end:].strip()
        if trailing and not re.fullmatch(r"Successfully exported \d+ workflows?\.", trailing):
            raise ValueError("n8n export included unexpected output")
        workflows = _export_payload(payload)
    except json.JSONDecodeError as exc:
        raise ValueError("n8n export was not valid JSON") from exc
    candidates = []
    for workflow in workflows:
        try:
            candidates.append(safe_name(str(workflow.get("name") or "workflow")))
        except ValueError:
            candidates.append("workflow.json")
    counts = Counter(candidates)
    used: set[str] = set()
    saved_count = 0
    for workflow, candidate in zip(workflows, candidates):
        filename = _workflow_filename(workflow, used, force_suffix=counts[candidate] > 1)
        saved, _ = store.save(workflow, filename)
        saved_count += int(saved)
    return saved_count, len(workflows)


def restore_version(store: Store, rev: str, name: str, output: str | Path) -> Path:
    """Write a saved revision to a new file without changing the Git store."""
    target = Path(output).expanduser().resolve()
    if target.is_relative_to(store.path):
        raise ValueError("restore output must be outside the version store")
    workflow = store.get(rev, name)
    with target.open("x", encoding="utf-8") as handle:
        handle.write(serialize(workflow))
    return target


def _identity(node: dict[str, Any]) -> str:
    copy = {key: value for key, value in node.items() if key != "name"}
    return json.dumps(copy, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def compare_with_renames(old: dict[str, Any], new: dict[str, Any]) -> list[Change]:
    """Recognize an unambiguous node rename and suppress its link-name noise."""
    old_clean, new_clean = clean(old), clean(new)
    old_nodes = {node["name"]: node for node in old_clean["nodes"]}
    new_nodes = {node["name"]: node for node in new_clean["nodes"]}
    removed = old_nodes.keys() - new_nodes.keys()
    added = new_nodes.keys() - old_nodes.keys()
    old_by_identity: dict[str, list[str]] = defaultdict(list)
    new_by_identity: dict[str, list[str]] = defaultdict(list)
    for name in removed:
        old_by_identity[_identity(old_nodes[name])].append(name)
    for name in added:
        new_by_identity[_identity(new_nodes[name])].append(name)
    renamed: dict[str, str] = {}
    for identity, previous_names in old_by_identity.items():
        current_names = new_by_identity.get(identity, [])
        if len(previous_names) == len(current_names) == 1:
            renamed[current_names[0]] = previous_names[0]
    if not renamed:
        return compare(old_clean, new_clean)
    aligned_new = deepcopy(new_clean)
    for node in aligned_new["nodes"]:
        node["name"] = renamed.get(node["name"], node["name"])
    aligned_connections = {}
    for source, kinds in aligned_new["connections"].items():
        aligned_connections[renamed.get(source, source)] = kinds
        for branches in kinds.values():
            for branch in branches:
                for target in branch:
                    target["node"] = renamed.get(target["node"], target["node"])
    aligned_new["connections"] = aligned_connections
    changes = [
        Change("renamed", current, "flow", "name", previous, current)
        for current, previous in sorted(renamed.items())
    ]
    changes.extend(compare(old_clean, aligned_new))
    return changes
