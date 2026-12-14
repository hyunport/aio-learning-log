# /// script
# requires-python = ">=3.10"
# dependencies = ["textual", "httpx"]
# ///
"""Terminal client for My Diet Kit. Run: uv run tools/diet-tui.py"""

from __future__ import annotations

import math
from typing import Any

import httpx
from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll
from textual.widgets import Button, Footer, Header, Input, Select, Static, TextArea


WEBHOOK_URL = "http://localhost:5678/webhook/my-diet-kit"
MODES = {
    "cutting": ("감량", 1500),
    "bulk": ("벌크업", 2800),
    "keto": ("키토", 1800),
    "intermittent": ("간헐적 단식", 1600),
}
SAMPLE_FACTS = (
    "아침: 사과(100kcal), 그릭요거트(150kcal)\n"
    "점심: 현미밥과 닭가슴살 샐러드(650kcal)\n"
    "저녁: 달걀과 두유(350kcal)"
)


def response_data(response: httpx.Response) -> dict[str, Any]:
    """Read the webhook contract and turn failures into readable messages."""
    try:
        data = response.json()
    except ValueError as error:
        raise ValueError(
            f"HTTP {response.status_code}: JSON 응답이 아닙니다. "
            "n8n 웹훅 주소와 워크플로우 상태를 확인하세요."
        ) from error
    if response.is_error:
        detail = data.get("error") or data.get("message") if isinstance(data, dict) else data
        raise ValueError(f"HTTP {response.status_code}: {detail or '요청 처리에 실패했습니다.'}")
    if isinstance(data, list) and len(data) == 1:
        data = data[0]
    if not isinstance(data, dict):
        raise ValueError("웹훅 응답이 JSON 객체가 아닙니다.")
    required = ("total_kcal", "needs_check_count", "route", "published", "coaching", "codes")
    missing = [name for name in required if name not in data]
    if missing:
        raise ValueError("웹훅 응답에 필요한 항목이 없습니다: " + ", ".join(missing))
    for name in ("total_kcal", "needs_check_count"):
        value = data[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f"웹훅 응답의 {name} 값이 올바른 숫자가 아닙니다.")
    if not isinstance(data["published"], bool) or not isinstance(data["coaching"], str):
        raise ValueError("웹훅 응답의 published 또는 coaching 형식이 올바르지 않습니다.")
    if not isinstance(data["codes"], list):
        raise ValueError("웹훅 응답의 codes가 목록이 아닙니다.")
    return data


class DietApp(App):
    TITLE = "My Diet Kit"
    SUB_TITLE = "터미널 식단 코칭"
    BINDINGS = [
        Binding("q", "quit", "종료"),
        Binding("ctrl+q", "quit", "종료", show=False, priority=True),
        Binding("ctrl+enter", "submit", "코칭 요청", priority=True),
        Binding("escape", "leave_editor", "입력창 나가기", show=False),
    ]
    CSS = """
    Screen { background: $background; }
    #body { padding: 1 2; }
    .field-label { margin-top: 1; text-style: bold; height: auto; }
    #intro, #hint { color: $text-muted; height: auto; }
    #mode { margin-top: 1; }
    #facts { height: 8; min-height: 5; margin-top: 1; border: round $primary; }
    #request { margin-top: 1; }
    #submit { margin: 1 0; width: 100%; }
    #status { height: auto; padding: 1; background: $panel; }
    #result { height: auto; margin-top: 1; padding: 1 2; border: round $primary; }
    #result-title { text-style: bold; color: $accent; height: auto; }
    #summary, #coaching, #codes { height: auto; margin-top: 1; }
    .error { color: $error; }
    """

    def __init__(self) -> None:
        super().__init__()
        self.busy = False

    def compose(self) -> ComposeResult:
        yield Header()
        with VerticalScroll(id="body"):
            yield Static("식단을 적고 AI 코칭을 요청하세요. 음식별 kcal를 적으면 합산이 정확해집니다.", id="intro")
            yield Static("다이어트 모드", classes="field-label")
            yield Select(
                [(f"{label} · {kind} · 기준 {goal:,}kcal", kind) for kind, (label, goal) in MODES.items()],
                value="cutting", allow_blank=False, id="mode",
            )
            yield Static("식단 기록", classes="field-label")
            yield TextArea(SAMPLE_FACTS, soft_wrap=True, id="facts")
            yield Static("예: 아침: 사과(100kcal) / 점심: 덮밥(650kcal) · Enter 줄바꿈", id="hint")
            yield Static("요청사항 · Enter로 요청", classes="field-label")
            yield Input(value="오늘 식단 피드백 부탁해요", id="request")
            yield Button("🚀 AI 코칭 요청", variant="primary", id="submit")
            yield Static("대기 중 · 입력창 밖에서 q로 종료, 입력 중에는 Ctrl+Q", id="status")
            with Vertical(id="result"):
                yield Static("코칭 결과", id="result-title")
                yield Static("요청하면 총 칼로리와 점검 결과가 여기에 표시됩니다.", id="summary")
                yield Static("", id="coaching", markup=False)
                yield Static("", id="codes", markup=False)
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#facts", TextArea).focus()

    def action_leave_editor(self) -> None:
        self.query_one("#submit", Button).focus()

    @on(Button.Pressed, "#submit")
    def request_clicked(self) -> None:
        self.action_submit()

    @on(Input.Submitted, "#request")
    def request_entered(self) -> None:
        self.action_submit()

    def action_submit(self) -> None:
        if self.busy:
            return
        facts = self.query_one("#facts", TextArea).text.strip()
        if not facts:
            self.set_status("식단 기록을 먼저 입력해 주세요.", error=True)
            self.query_one("#facts", TextArea).focus()
            return
        kind = str(self.query_one("#mode", Select).value)
        payload = {
            "kind": kind,
            "facts": facts,
            "request": self.query_one("#request", Input).value.strip(),
        }
        self.busy = True
        button = self.query_one("#submit", Button)
        button.disabled = True
        button.label = "AI 코칭을 작성하고 있습니다…"
        self.query_one("#summary", Static).update("응답을 기다리고 있습니다…")
        self.query_one("#coaching", Static).update("")
        self.query_one("#codes", Static).update("")
        self.set_status("n8n에 요청 중 · 화면은 계속 조작할 수 있습니다.")
        self.fetch_coaching(payload)

    def set_status(self, message: str, *, error: bool = False) -> None:
        status = self.query_one("#status", Static)
        status.set_class(error, "error")
        status.update(Text(message))

    @work(exclusive=True)
    async def fetch_coaching(self, payload: dict[str, str]) -> None:
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(90.0, connect=5.0), trust_env=False,
            ) as client:
                response = await client.post(WEBHOOK_URL, json=payload)
            data = response_data(response)
            self.show_result(data, payload["kind"])
            self.set_status("코칭 결과를 받았습니다. 식단을 수정해 다시 요청할 수 있습니다.")
        except httpx.TimeoutException:
            self.show_error("응답 대기 시간이 초과되었습니다. n8n 실행 내역을 확인하고 다시 요청하세요.")
        except httpx.ConnectError:
            self.show_error("n8n에 연결할 수 없습니다. localhost:5678 실행 상태와 웹훅 게시 여부를 확인하세요.")
        except httpx.RequestError as error:
            self.show_error(f"웹훅 통신 오류: {error}")
        except ValueError as error:
            self.show_error(str(error))
        finally:
            self.busy = False
            button = self.query_one("#submit", Button)
            button.disabled = False
            button.label = "🚀 AI 코칭 요청"

    def show_error(self, message: str) -> None:
        self.set_status(message, error=True)
        self.query_one("#summary", Static).update("결과를 받지 못했습니다. 입력을 유지했으니 다시 요청할 수 있습니다.")

    def show_result(self, data: dict[str, Any], submitted_kind: str) -> None:
        label, fallback_goal = MODES[submitted_kind]
        goal = data.get("max_kcal", fallback_goal)
        if isinstance(goal, bool) or not isinstance(goal, (int, float)) or not math.isfinite(goal) or goal <= 0:
            goal = fallback_goal
        total = data["total_kcal"]
        summary = Text()
        summary.append(f"{label} · {submitted_kind}\n", style="bold")
        summary.append(f"총 {total:,.0f}kcal / 모드 기준 {goal:,.0f}kcal ({total / goal:.0%})\n")
        summary.append(f"점검 필요 항목: {data['needs_check_count']:g}개\n")
        summary.append("승인 · " if data["published"] else "검토 필요 · ", style="green" if data["published"] else "yellow")
        summary.append(str(data["route"]))
        self.query_one("#summary", Static).update(summary)
        self.query_one("#coaching", Static).update(Text(data["coaching"]))
        codes = ", ".join(str(code) for code in data["codes"]) or "없음"
        self.query_one("#codes", Static).update(Text(f"검출 코드: {codes}"))


if __name__ == "__main__":
    DietApp().run()
