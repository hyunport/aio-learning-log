import json

import pytest

from tver.extras import assert_no_secrets, secret_locations, workflow_files


def test_secret_is_rejected_without_echoing_value():
    fake = "sk-proj-" + "A1" * 20
    workflow = {"nodes": [{"parameters": {"apiKey": fake}}], "connections": {}}
    with pytest.raises(ValueError) as error:
        assert_no_secrets(workflow)
    assert fake not in str(error.value)
    assert "nodes[0].parameters.apiKey" in str(error.value)


def test_secret_field_and_n8n_expression():
    assert secret_locations({"api_key": "a" * 30}) == ["$.api_key"]
    assert secret_locations({"api_key": "={{ $env.OPENAI_API_KEY }}"}) == []
    assert secret_locations({"text": "={{ $('Question webhook').first().json.body.question }}"}) == []
    assert secret_locations({"authentication": "predefinedCredentialType"}) == []


def test_selects_only_workflow_json(tmp_path):
    (tmp_path / "helpdesk.json").write_text(json.dumps({"nodes": [], "connections": {}}))
    (tmp_path / "cases.json").write_text(json.dumps({"cases": []}))
    (tmp_path / "broken.json").write_text("{" )
    (tmp_path / "notes.md").write_text("memo")
    selected, skipped = workflow_files(tmp_path)
    assert [p.name for p in selected] == ["helpdesk.json"]
    assert [p.name for p in skipped] == ["broken.json", "cases.json"]
