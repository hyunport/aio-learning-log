from copy import deepcopy
import json
import subprocess

import pytest

from tver.operations import compare_with_renames, pull_workflows, restore_version
from tver.store import Store
from test_engine import workflow


def test_pure_rename_including_links_is_one_change():
    old = workflow()
    new = deepcopy(old)
    new["nodes"][1]["name"] = "Renamed Model"
    new["connections"]["Start"]["main"][0][0]["node"] = "Renamed Model"
    changes = compare_with_renames(old, new)
    assert len(changes) == 1
    assert changes[0].op == "renamed"
    assert changes[0].before == "Model"
    assert changes[0].after == "Renamed Model"


def test_ambiguous_or_changed_node_is_not_guessed():
    old = workflow()
    new = deepcopy(old)
    new["nodes"][1]["name"] = "Renamed Model"
    new["nodes"][1]["parameters"]["model"]["value"] = "nano"
    assert all(change.op != "renamed" for change in compare_with_renames(old, new))


def test_restore_writes_file_without_new_version(tmp_path):
    store = Store(tmp_path / "repo")
    store.save(workflow(), "helpdesk.json")
    rev = store.versions("helpdesk.json")[0].rev
    output = tmp_path / "restored.json"
    restore_version(store, rev, "helpdesk.json", output)
    assert json.loads(output.read_text(encoding="utf-8"))["nodes"][0]["name"] == "Model"
    assert len(store.versions("helpdesk.json")) == 1
    with pytest.raises(FileExistsError):
        restore_version(store, rev, "helpdesk.json", output)
    with pytest.raises(ValueError):
        restore_version(store, rev, "helpdesk.json", store.path / "inside.json")


def test_pull_uses_read_only_export_and_skips_second_identical_save(tmp_path):
    store = Store(tmp_path / "repo")
    commands = []

    def runner(args, **kwargs):
        commands.append(args)
        assert kwargs["capture_output"] is True
        return subprocess.CompletedProcess(args, 0, json.dumps([workflow()]), "")

    assert pull_workflows(store, runner=runner) == (1, 1)
    assert pull_workflows(store, runner=runner) == (0, 1)
    assert commands == [["docker", "exec", "day65-n8n-n8n-1", "n8n", "export:workflow", "--all", "--output=/dev/stdout"]] * 2
    assert len(store.versions("example.json")) == 1


def test_pull_does_not_expose_export_error(tmp_path):
    def runner(args, **kwargs):
        return subprocess.CompletedProcess(args, 1, "", "secret=abc")

    with pytest.raises(ValueError, match="read-only export failed") as exc:
        pull_workflows(Store(tmp_path / "repo"), runner=runner)
    assert "secret=abc" not in str(exc.value)


def test_pull_accepts_n8n_success_line_after_json(tmp_path):
    def runner(args, **kwargs):
        return subprocess.CompletedProcess(args, 0, json.dumps([workflow()]) + "Successfully exported 1 workflows.\n", "")

    assert pull_workflows(Store(tmp_path / "repo"), runner=runner) == (1, 1)


def test_pull_duplicate_names_stay_stable_when_export_order_changes(tmp_path):
    store = Store(tmp_path / "repo")
    first = workflow()
    second = deepcopy(first)
    first["id"] = "workflow-a"
    second["id"] = "workflow-b"
    second["nodes"][0]["parameters"]["path"] = "two"
    orders = [[first, second], [second, first]]

    def runner(args, **kwargs):
        return subprocess.CompletedProcess(args, 0, json.dumps(orders.pop(0)), "")

    assert pull_workflows(store, runner=runner) == (2, 2)
    assert pull_workflows(store, runner=runner) == (0, 2)
