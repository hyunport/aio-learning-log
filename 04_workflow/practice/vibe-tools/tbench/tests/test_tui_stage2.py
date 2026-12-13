from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from textual.widgets import DataTable, OptionList, Static

from tbench.tui import TBenchApp


@pytest.mark.asyncio
async def test_r5_tui_pick_request_and_run_with_selected_body(fake_server, tmp_path: Path, monkeypatch) -> None:
    """R5: TUI에서 요청 목록(r)을 열어 하나를 고르면 그 본문으로 실행됨."""
    monkeypatch.setenv("TBENCH_HOME", str(tmp_path / "home"))
    req_dir = tmp_path / "requests"
    req_dir.mkdir()
    req_a = req_dir / "faq-password.json"
    req_b = req_dir / "faq-vpn-nocache.json"
    req_a.write_text(json.dumps({"question": "비밀번호 초기화"}), encoding="utf-8")
    req_b.write_text(json.dumps({"question": "VPN 안 됨", "no_cache": True}), encoding="utf-8")

    url = fake_server.configure()
    app = TBenchApp(url=url, n=2, requests_dir=str(req_dir))

    async with app.run_test() as pilot:
        table = app.query_one("#calls-table", DataTable)
        for _ in range(40):
            if table.row_count == 2 and app.last_report is not None:
                break
            await asyncio.sleep(0.02)
            await pilot.pause()

        # Open request picker with 'r'
        await pilot.press("r")
        await pilot.pause()
        opt_list = app.query_one("#requests-list", OptionList)
        assert not opt_list.has_class("hidden")
        assert opt_list.option_count >= 2

        # Move down to second option (faq-vpn-nocache.json) and press enter
        await pilot.press("down", "enter")
        for _ in range(40):
            if app.body_file and "faq-vpn-nocache.json" in app.body_file and app.last_report is not None:
                if len(fake_server.behavior.received_bodies) >= 4:
                    break
            await asyncio.sleep(0.02)
            await pilot.pause()

        assert app.body_file is not None
        assert "faq-vpn-nocache.json" in app.body_file
        last_body = json.loads(fake_server.behavior.received_bodies[-1].decode("utf-8"))
        assert last_body == {"question": "VPN 안 됨", "no_cache": True}


@pytest.mark.asyncio
async def test_tui_save_history_and_compare_keys(fake_server, tmp_path: Path, monkeypatch) -> None:
    """R3 · R13: TUI에서 [s] 저장, [h] 기록 조회, 두 번 저장 후 [c] 비교 표 표시."""
    monkeypatch.setenv("TBENCH_HOME", str(tmp_path / "home"))
    url = fake_server.configure()
    app = TBenchApp(url=url, n=2)

    async with app.run_test() as pilot:
        for _ in range(40):
            if app.last_report is not None:
                break
            await asyncio.sleep(0.02)
            await pilot.pause()

        # Save twice via 's'
        await pilot.press("s")
        await pilot.pause()
        await asyncio.sleep(0.01)
        await pilot.press("s")
        await pilot.pause()

        info = app.query_one("#info-panel", Static)
        assert "저장됨:" in str(info.render())

        # Show history via 'h'
        await pilot.press("h")
        await pilot.pause()
        hist_text = str(info.render())
        assert "시각 (UTC)" in hist_text
        assert "/webhook/test" in hist_text

        # Compare recent two via 'c'
        await pilot.press("c")
        await pilot.pause()
        cmp_text = str(info.render())
        assert "p50 (s)" in cmp_text
        assert "p95 (s)" in cmp_text
        assert "변화율" in cmp_text
