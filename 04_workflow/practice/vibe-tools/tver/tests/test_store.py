from copy import deepcopy

from tver.engine import compare
from tver.store import Store
from test_engine import workflow


def test_save_deduplicates_and_compares_versions(tmp_path):
    store = Store(tmp_path / "repo")
    first = workflow()
    saved, _ = store.save(first, "helpdesk.json")
    assert saved
    saved, message = store.save(deepcopy(first), "helpdesk.json")
    assert not saved and message == "no change"
    assert len(store.versions("helpdesk.json")) == 1

    second = deepcopy(first)
    second["nodes"][1]["parameters"]["model"]["value"] = "nano"
    saved, _ = store.save(second, "helpdesk.json")
    assert saved
    versions = store.versions("helpdesk.json")
    assert len(versions) == 2
    changes = compare(store.get(versions[1].rev, "helpdesk.json"), store.get(versions[0].rev, "helpdesk.json"))
    assert len(changes) == 1 and changes[0].category == "model"


def test_position_only_does_not_commit(tmp_path):
    store = Store(tmp_path / "repo")
    old = workflow()
    store.save(old, "helpdesk.json")
    new = deepcopy(old)
    new["nodes"][0]["position"] = [50, 50]
    saved, _ = store.save(new, "helpdesk.json")
    assert not saved
