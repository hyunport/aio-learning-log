from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from textual.widgets import DataTable, Label

from tbench.tui import TBenchApp


@pytest.mark.asyncio
async def test_r2_tui_streams_rows_and_updates_sparkline_and_summary(fake_server, tmp_path: Path, monkeypatch) -> None:
    """R2: TUI에서 결과가 오는 대로 표에 한 줄씩 추가되고 스파크라인과 요약, timings가 갱신됨."""
    monkeypatch.setenv("TBENCH_HOME", str(tmp_path / "home"))
    save_file = tmp_path / "tui_saved.json"
    url = fake_server.configure(
        delay_seconds=0.05,
        first_call_delay_seconds=0.12,
        timings={"classify_ms": 0, "data_ms": 22, "answer_ms": 1080, "total_ms": 1130},
    )

    app = TBenchApp(url=url, n=4, save_path=str(save_file))
    async with app.run_test() as pilot:
        table = app.query_one("#calls-table", DataTable)
        # Wait until all 4 calls complete in the background worker
        for _ in range(50):
            if table.row_count == 4 and app.last_report is not None:
                break
            await asyncio.sleep(0.03)
            await pilot.pause()

        assert table.row_count == 4
        first_row = table.get_row_at(0)
        assert first_row[0] == "1"
        assert first_row[1] == "200"
        assert "first call" in first_row[3]

        spark_text = str(app.query_one("#sparkline-label", Label).render())
        assert len(spark_text.strip()) == 4

        summary_text = str(app.query_one("#summary-label", Label).render())
        assert "완료 4/4" in summary_text
        assert "실패 0" in summary_text
        assert "첫 호출 제외 p50" in summary_text

        timings_text = str(app.query_one("#timings-label", Label).render())
        assert "단계 평균:" in timings_text
        assert "answer 1080" in timings_text
        assert save_file.exists()
