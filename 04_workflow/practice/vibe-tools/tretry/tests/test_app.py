import asyncio

from textual.widgets import DataTable

from tretry.app import TretryLogApp
from tretry.log import Logger


def test_log_app_ranks_targets_and_failed_filter(tmp_path):
    path = tmp_path / "app.jsonl"
    logger = Logger(path)
    for number in range(3):
        logger.write(run="run-a", kind="command", target="target-a", attempt=number + 1,
                     started=number, seconds=0.1, ok=False, error=f"exit {number + 1}")
    logger.write(run="run-b", kind="command", target="target-b", attempt=1,
                 started=0, seconds=0.1, ok=True)

    async def exercise():
        app = TretryLogApp(path)
        async with app.run_test() as pilot:
            targets = app.query_one("#targets", DataTable)
            attempts = app.query_one("#attempts", DataTable)
            assert targets.get_row_at(0)[0] == "target-a"
            assert attempts.row_count == 3
            logger.write(run="run-c", kind="command", target="target-c", attempt=1,
                         started=0, seconds=0.1, ok=False, error="exit 2")
            await pilot.press("r")
            assert targets.row_count == 3
            await pilot.press("f")
            assert attempts.row_count == 3
            await pilot.press("down")
            await pilot.press("down")
            await pilot.pause()
            assert app.current_target == "target-b"
            assert attempts.row_count == 0
            await pilot.press("f")
            assert attempts.row_count == 1
            await pilot.press("q")

    asyncio.run(exercise())
