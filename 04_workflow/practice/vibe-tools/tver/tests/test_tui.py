import asyncio
from copy import deepcopy
import json

from tver.store import Store
from tver.tui import TverApp
from test_engine import workflow


def test_tui_shows_versions_and_saves(tmp_path):
    file = tmp_path / "helpdesk.json"
    file.write_text(json.dumps(workflow()), encoding="utf-8")
    store = Store(tmp_path / "repo")
    store.save(workflow(), file.name)
    changed = deepcopy(workflow())
    changed["nodes"][1]["parameters"]["model"]["value"] = "nano"
    file.write_text(json.dumps(changed), encoding="utf-8")

    async def exercise():
        app = TverApp(file, store)
        async with app.run_test() as pilot:
            await pilot.pause()
            assert len(app.history) == 1
            await pilot.press("s")
            await pilot.pause()
            assert len(store.versions(file.name)) == 2
            assert "1 change(s)" in str(app.query_one("#changes").root.label)

    asyncio.run(exercise())
