from pathlib import Path

import pytest

from tflow import main
from tflow.parser import build_execution_trees, get_branch_label, parse_workflow
from tflow.renderer import generate_mermaid_markdown, render_ascii_tree

FIX = Path(__file__).parent / "fixtures"


def _count(trees, pred):
    def walk(t):
        return int(pred(t)) + sum(walk(c) for c in t.children)

    return sum(walk(t) for t in trees)


@pytest.mark.parametrize(
    "name,nodes,main_e,ai_e",
    [
        ("meeting-agent", 7, 5, 1),
        ("it-agent", 14, 11, 3),
        ("lab03-example2-isolated", 18, 19, 1),
    ],
)
def test_counts(name, nodes, main_e, ai_e):
    wf = parse_workflow(FIX / f"{name}.json")
    assert (wf.node_count, len(wf.main_edges), len(wf.ai_edges)) == (nodes, main_e, ai_e)
    assert wf.warnings == []


def test_it_agent_tree_and_subnodes():
    wf = parse_workflow(FIX / "it-agent.json")
    out = render_ascii_tree(wf)
    assert "(true) Has user?" in out and "(false) Reject empty" in out
    agent = wf.nodes["IT help agent"]
    assert [(s.kind, s.name) for s in agent.sub_nodes] == [
        ("model", "OpenAI chat model"),
        ("tool", "Search FAQ"),
        ("tool", "Get ticket"),
    ]
    trees = build_execution_trees(wf)
    assert len(trees) == 1
    assert _count(trees, lambda t: t.node.name == "Send result" and t.is_reconvergent) == 1
    assert _count(trees, lambda t: t.node.name == "OpenAI chat model") == 0


def test_switch_labels():
    wf = parse_workflow(FIX / "lab03-example2-isolated.json")
    sw = wf.nodes["Route by type"]
    assert [get_branch_label(sw, i) for i in range(5)] == ["it", "meeting", "other", "needs input", "fallback"]
    trees = build_execution_trees(wf)
    assert _count(trees, lambda t: t.node.name == "Collect results" and t.is_reconvergent) == 3


def test_broken_warnings():
    wf = parse_workflow(FIX / "broken.json")
    assert len(wf.warnings) == 2
    assert any("NonExistentNode" in w for w in wf.warnings)
    assert any("OrphanNode" in w for w in wf.warnings)


def test_mermaid_ids_normalized():
    md = generate_mermaid_markdown(parse_workflow(FIX / "it-agent.json"), "it-agent.json")
    assert "```mermaid" in md and "flowchart TD" in md
    assert 'n1["Has question?<br/>[if]"]' in md
    assert "n1 -->|true| n2" in md and "-.->|tool|" in md and "-.->|model|" in md


def test_cli_md(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    src = tmp_path / "it-agent.json"
    src.write_text((FIX / "it-agent.json").read_text(encoding="utf-8"), encoding="utf-8")
    assert main([str(src), "--md"]) == 0
    assert (tmp_path / "it-agent.json.md").read_text(encoding="utf-8").count("```") == 2
    assert main([str(FIX / "broken.json"), "--text"]) == 0
    assert "경고 2건" in capsys.readouterr().out
    assert main([str(tmp_path / "nope.json")]) == 2


def test_sticky_note_not_flagged():
    from tflow.parser import parse_workflow_data

    raw = {
        "name": "sticky",
        "nodes": [
            {"name": "Hook", "type": "n8n-nodes-base.webhook"},
            {"name": "Note", "type": "n8n-nodes-base.stickyNote", "parameters": {"content": "memo"}},
            {"name": "Lonely", "type": "n8n-nodes-base.code"},
        ],
        "connections": {},
    }
    warnings = parse_workflow_data(raw).warnings
    assert not any("'Note'" in w for w in warnings)
    assert any("'Lonely'" in w for w in warnings)  # 일반 노드는 여전히 경고
