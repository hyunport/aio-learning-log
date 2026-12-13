"""Textual dashboard for operations status."""

from __future__ import annotations

import asyncio

from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.widgets import DataTable, Footer, Input, Markdown, Static, TabbedContent, TabPane

from tops.client import ReadError, ask, brief, facts, post
from tops.tools import tool_lines
from tops.view import AREA_LABELS, STATUS_ICONS, ask_lines, status_lines


class OpsApp(App[None]):
    """A read-only tabbed view of areas, brief, ask, audit, and tools."""

    TITLE = "tops operations"
    BINDINGS = [
        ("r", "refresh", "Refresh"),
        ("?", "ask_question", "Ask"),
        ("q", "quit", "Quit"),
    ]
    CSS = """
    Screen { layout: vertical; }
    #summary { height: 1; padding: 0 1; background: $boost; }
    TabbedContent { height: 1fr; }
    DataTable { height: 1fr; }
    #brief-content, #audit-content, #tools-content, #ask-result { height: 1fr; padding: 1 2; overflow: auto; }
    #ask-input { dock: bottom; margin: 1 2; }
    Footer { height: 1; }
    """

    def __init__(
        self,
        n8n: str | None = None,
        api: str | None = None,
        facts_file: str | None = None,
        from_date: str | None = None,
        to_date: str | None = None,
    ) -> None:
        super().__init__()
        self.n8n = n8n
        self.api = api
        self.facts_file = facts_file
        self.from_date = from_date
        self.to_date = to_date

    def compose(self) -> ComposeResult:
        yield Static("Loading operations status…", id="summary")
        with TabbedContent(initial="areas-pane"):
            with TabPane("Areas", id="areas-pane"):
                yield DataTable(id="areas-table", cursor_type="row", zebra_stripes=True)
            with TabPane("Brief", id="brief-pane"):
                yield Markdown("not available", id="brief-content")
            with TabPane("Ask", id="ask-pane"):
                with Vertical():
                    yield Static("not available", id="ask-result")
                    yield Input(placeholder="Ask an operations question", id="ask-input")
            with TabPane("Audit", id="audit-pane"):
                yield Static("not available", id="audit-content")
            with TabPane("Tools", id="tools-pane"):
                yield Static("not available", id="tools-content")
        yield Footer()

    async def on_mount(self) -> None:
        table = self.query_one("#areas-table", DataTable)
        table.add_columns("Area", "Health", "Details")
        await self.refresh_data()
        table.focus()

    async def action_refresh(self) -> None:
        await self.refresh_data()

    async def action_ask_question(self) -> None:
        self.query_one(TabbedContent).active = "ask-pane"
        self.query_one("#ask-input", Input).focus()

    async def refresh_data(self) -> None:
        await asyncio.gather(
            self._load_areas(), self._load_brief(), self._load_audit(), self._load_tools()
        )

    async def _load_areas(self) -> None:
        try:
            data = await asyncio.to_thread(
                facts, self.n8n, self.facts_file, self.from_date, self.to_date
            )
        except (ReadError, ValueError):
            self.query_one("#summary", Static).update("Operations status not available")
            self._show_area_unavailable()
            return

        period = data.get("period", {})
        period_text = ""
        if isinstance(period, dict) and (period.get("from") or period.get("to")):
            period_text = f" · {period.get('from', '')} – {period.get('to', '')}".strip()
        headline = status_lines(data)[0]
        self.query_one("#summary", Static).update(f"{headline}{period_text}")
        table = self.query_one("#areas-table", DataTable)
        table.clear()
        health = data.get("health", {})
        lines = status_lines(data)[1:]
        for (area, label), line in zip(AREA_LABELS.items(), lines, strict=True):
            status = health.get(area, "unknown")
            icon = STATUS_ICONS.get(str(status).lower(), "⚪")
            detail = line.split(" ", 1)[1][len(label):].strip()
            table.add_row(label, f"{icon} {status}", detail or "—", key=area)

        ask_message = "Enter a question, or select Audit to review past questions."
        if not self.n8n:
            ask_message = "not available"
        self.query_one("#ask-result", Static).update(ask_message)

    def _show_area_unavailable(self) -> None:
        self.query_one("#summary", Static).update("Operations status not available")
        table = self.query_one("#areas-table", DataTable)
        table.clear()
        for area in AREA_LABELS.values():
            table.add_row(area, "⚪ unknown", "not available")

    async def _load_brief(self) -> None:
        if not self.n8n:
            self.query_one("#brief-content", Markdown).update("not available")
            return
        try:
            result = await asyncio.to_thread(
                brief, self.n8n, self.from_date, self.to_date
            )
        except (ReadError, ValueError):
            self.query_one("#brief-content", Markdown).update("not available")
            return
        self.query_one("#brief-content", Markdown).update(result["markdown"])

    async def _load_audit(self) -> None:
        if not self.api:
            self.query_one("#audit-content", Static).update("not available")
            return
        try:
            result = await asyncio.to_thread(post, self.api, "/audit/list", {})
        except (ReadError, ValueError):
            self.query_one("#audit-content", Static).update("not available")
            return
        events = result.get("events") if isinstance(result, dict) else None
        if not isinstance(events, list):
            self.query_one("#audit-content", Static).update("not available")
            return
        rows = []
        for event in events:
            if not isinstance(event, dict):
                continue
            question = event.get("question", "")
            area = event.get("area", "unknown")
            router = event.get("router", "unknown")
            refusal = f" · refused ({event['reason']})" if event.get("refused") else ""
            rows.append(f"{question} · {area} · {router}{refusal}")
        self.query_one("#audit-content", Static).update("\n".join(rows) or "No audit events")

    async def _load_tools(self) -> None:
        lines = await asyncio.to_thread(
            tool_lines,
            self.api,
            self.from_date or "2026-10-26",
            self.to_date or "2026-10-30",
        )
        self.query_one("#tools-content", Static).update("\n".join(lines))

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        question = event.value.strip()
        if not question:
            return
        if not self.n8n:
            self.query_one("#ask-result", Static).update("not available")
            return
        self.query_one("#ask-result", Static).update("Loading answer…")
        try:
            result = await asyncio.to_thread(ask, self.n8n, question)
        except (ReadError, ValueError):
            self.query_one("#ask-result", Static).update("not available")
        else:
            self.query_one("#ask-result", Static).update("\n".join(ask_lines(result)))
        event.input.value = ""
