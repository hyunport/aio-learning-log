from copy import deepcopy

from tver.engine import clean, compare, serialize, summary


def workflow():
    return {
        "name": "Example",
        "id": "export-a",
        "nodes": [
            {"name": "Start", "type": "n8n-nodes-base.webhook", "id": "a", "position": [0, 0], "parameters": {"path": "one"}},
            {"name": "Model", "type": "@n8n/n8n-nodes-langchain.lmChatOpenAi", "id": "b", "position": [1, 0], "parameters": {"model": {"value": "mini"}}},
        ],
        "connections": {"Start": {"main": [[{"node": "Model", "type": "main", "index": 0}]]}},
    }


def test_export_noise_is_ignored():
    old = workflow()
    new = deepcopy(old)
    new["id"] = "export-b"
    new["nodes"].reverse()
    new["nodes"][0]["id"] = "new-id"
    new["nodes"][0]["position"] = [99, 99]
    assert compare(old, new) == []
    assert serialize(old) == serialize(new)


def test_model_and_flow_are_separate():
    old = workflow()
    new = deepcopy(old)
    new["nodes"][1]["parameters"]["model"]["value"] = "nano"
    new["nodes"][0]["parameters"]["path"] = "two"
    changes = compare(old, new)
    assert len(changes) == 2
    assert summary(changes) == "2 change(s) · model 1 · prompt 0 · flow 1"


def test_long_prompt_shows_added_line():
    old = workflow()
    old["nodes"].append({"name": "Answer", "type": "@n8n/n8n-nodes-langchain.agent", "parameters": {"options": {"systemMessage": "A" * 90}}})
    new = deepcopy(old)
    new["nodes"][-1]["parameters"]["options"]["systemMessage"] += "\nUse FAQ-003."
    change = compare(old, new)[0]
    assert change.category == "prompt"
    assert "+Use FAQ-003." in change.lines


def test_invalid_workflow():
    try:
        clean({"nodes": []})
    except ValueError as exc:
        assert "not an n8n workflow" in str(exc)
    else:
        raise AssertionError("invalid workflow accepted")
