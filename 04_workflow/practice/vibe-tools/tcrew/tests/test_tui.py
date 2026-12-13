"""Textual TUI 단위 테스트: 스텝별 탭 추가(R2), 동적 YAML 역할 확장(R4) 검증"""

from __future__ import annotations

from pathlib import Path

import pytest
from textual.widgets import Input, TabbedContent, Tabs

from tcrew.llm import FakeProvider
from tcrew.models import CrewConfig, RoleConfig
from tcrew.ui import CrewApp


@pytest.mark.asyncio
async def test_tui_runs_pipeline_and_adds_tabs_for_each_step(tmp_path: Path) -> None:
    """R2: 파이프라인 각 단계가 완료될 때마다 탭이 생성되고 제목에 역할명과 ✔/0.0s가 들어간다."""
    config = CrewConfig(
        model="gpt-4.1-mini",
        roles=[
            RoleConfig(name="writer", system_prompt="공지 작성"),
            RoleConfig(name="reviewer", kind="reviewer", system_prompt="첫 줄 PASS/FIX 검토"),
            RoleConfig(name="editor", system_prompt="다듬기"),
        ],
    )
    app = CrewApp(config, FakeProvider(), question="서버 점검 공지", runs_dir=tmp_path)

    async with app.run_test() as pilot:
        # 워커 작업이 끝날 때까지 대기
        await pilot.pause(0.5)

        tabbed = app.query_one("#tabs", TabbedContent)
        panes = tabbed.query("TabPane")
        assert len(panes) == 3

        # 각 탭 라벨 검증
        tabs_widget = tabbed.query_one(Tabs)
        tab_labels = [str(tab.label) for tab in tabs_widget.query("Tab")]
        assert any("writer ✔" in label for label in tab_labels)
        assert any("reviewer ✔" in label and "[PASS]" in label for label in tab_labels)
        assert any("editor ✔" in label for label in tab_labels)

        # 상태 텍스트 확인
        assert "완료 — 3단계" in app.status_text
        assert len(app.log_paths) == 1
        assert Path(app.log_paths[0]).exists()


@pytest.mark.asyncio
async def test_tui_dynamic_roles_with_translator(tmp_path: Path) -> None:
    """R4: crew.yaml에 translator 같은 네 번째 역할이 추가되면 코드 변경 없이 탭 4개가 생성된다."""
    config = CrewConfig(
        model="gpt-4.1-mini",
        roles=[
            RoleConfig(name="writer", system_prompt="공지 작성"),
            RoleConfig(name="reviewer", kind="reviewer", system_prompt="검토"),
            RoleConfig(name="editor", system_prompt="다듬기"),
            RoleConfig(name="translator", system_prompt="영어 번역", inputs=["editor"]),
        ],
    )
    app = CrewApp(config, FakeProvider(), question="영문 번역 포함 공지", runs_dir=tmp_path)

    async with app.run_test() as pilot:
        await pilot.pause(0.5)

        tabbed = app.query_one("#tabs", TabbedContent)
        panes = tabbed.query("TabPane")
        assert len(panes) == 4

        tabs_widget = tabbed.query_one(Tabs)
        tab_labels = [str(tab.label) for tab in tabs_widget.query("Tab")]
        assert any("translator ✔" in label for label in tab_labels)
        assert "완료 — 4단계" in app.status_text


@pytest.mark.asyncio
async def test_tui_input_submit(tmp_path: Path) -> None:
    """질문 인자 없이 앱 기동 후 Input에 질문을 입력하고 Enter를 누르면 파이프라인이 실행된다."""
    config = CrewConfig(
        model="gpt-4.1-mini",
        roles=[
            RoleConfig(name="writer", system_prompt="작성"),
            RoleConfig(name="reviewer", kind="reviewer", system_prompt="검토"),
        ],
    )
    app = CrewApp(config, FakeProvider(), question=None, runs_dir=tmp_path)

    async with app.run_test() as pilot:
        assert app.query_one("#question", Input).value == ""

        # 질문 입력 후 제출
        await pilot.click("#question")
        await pilot.press(*list("VPN 업데이트"))
        await pilot.press("enter")
        await pilot.pause(0.5)

        assert len(app.steps) == 2
        assert "완료 — 2단계" in app.status_text


@pytest.mark.asyncio
async def test_tui_halts_on_unresolved_fix(tmp_path: Path) -> None:
    """검토자가 계속 FIX를 반환하면 writer ➔ reviewer ➔ writer#2 ➔ reviewer#2 후 멈춘다."""
    config = CrewConfig(
        model="gpt-4.1-mini",
        roles=[
            RoleConfig(name="writer", system_prompt="작성"),
            RoleConfig(name="reviewer", kind="reviewer", system_prompt="검토"),
            RoleConfig(name="editor", system_prompt="다듬기"),
        ],
    )
    provider = FakeProvider(
        {
            "writer": ["초안입니다", "초안 2입니다"],
            "reviewer": ["FIX\n날짜 누락", "FIX\n여전히 누락"],
        }
    )
    app = CrewApp(config, provider, question="서버 점검", runs_dir=tmp_path)

    async with app.run_test() as pilot:
        await pilot.pause(0.5)

        assert len(app.steps) == 4
        assert app.last_result is not None
        assert app.last_result.halted is True
        assert "멈춤 — 검토를 통과하지 못해" in app.status_text
