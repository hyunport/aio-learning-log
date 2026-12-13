"""Tests for TUI Stage 1: Prompts, Usage, and Compare tabs and reload action."""

from __future__ import annotations

import asyncio
from pathlib import Path

from textual.widgets import DataTable, Static

from tcost.tui import TcostApp


def test_tui_tabs_and_reload() -> None:
    lab75 = Path("/home/playdataport5325/port-aio/aio-01d4-stu/Last3Mon/75")
    ref_dir = lab75 / "reference"
    runs_dir = lab75 / "runs"

    async def _run() -> None:
        app = TcostApp(paths=[ref_dir, runs_dir])
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            prompts_table = app.query_one("#prompts-table", DataTable)
            compare_table = app.query_one("#compare-table", DataTable)
            usage_hour_table = app.query_one("#usage-hour-table", DataTable)
            status_bar = app.query_one("#status-bar", Static)

            # reference/ has 19 LLM prompt steps across 7 workflows
            assert prompts_table.row_count == 19
            assert compare_table.row_count == 19
            assert usage_hour_table.row_count >= 1
            assert "19 prompt(s)" in str(status_bar.render())

            # Trigger [r] reload action
            await pilot.press("r")
            await pilot.pause()
            assert prompts_table.row_count == 19

    asyncio.run(_run())
