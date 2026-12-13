"""Textual viewer for tretry JSONL logs."""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import DataTable, Static

from .log import read_log, stats


class TretryLogApp(App):
    TITLE = "tretry log"
    CSS = """
    Screen { layout: vertical; }
    #tables { height: 1fr; }
    #target-pane { width: 34%; }
    #attempt-pane { width: 1fr; }
    DataTable { height: 1fr; }
    #summary { height: 1; padding: 0 1; }
    """
    BINDINGS = [("f", "toggle_failed", "Failed only"), ("r", "reload", "Reload"), ("q", "quit", "Quit")]

    def __init__(self, path=None):
        super().__init__()
        self.path = path
        self.rows: list[dict] = []
        self.failed_only = False
        self.current_target: str | None = None

    def compose(self) -> ComposeResult:
        with Horizontal(id="tables"):
            with Vertical(id="target-pane"):
                yield DataTable(id="targets", cursor_type="row", zebra_stripes=True)
            with Vertical(id="attempt-pane"):
                yield DataTable(id="attempts", cursor_type="row", zebra_stripes=True)
        yield Static(id="summary")

    def on_mount(self) -> None:
        targets = self.query_one("#targets", DataTable)
        targets.add_columns("Target", "Runs", "Ok%", "Tries/run", "Failed", "Fallbacks", "P95s")
        attempts = self.query_one("#attempts", DataTable)
        attempts.add_columns("Run", "Try", "At +s", "Result", "Error")
        self.load_rows()

    def load_rows(self) -> None:
        self.rows = read_log(self.path)
        target_table = self.query_one("#targets", DataTable)
        target_table.clear()
        ranked = stats(self.rows)
        for item in ranked:
            target_table.add_row(item["target"], str(item["runs"]), f"{item['ok_percent']}%",
                                 f"{item['tries_per_run']:.2f}", str(item["failed"]),
                                 str(item["fallbacks"]), f"{item['p95_seconds']:.2f}", key=item["target"])
        if ranked:
            target_table.move_cursor(row=0)
            self.show_target(ranked[0]["target"])
        else:
            self.show_target(None)
        self.update_summary()

    def show_target(self, target: str | None) -> None:
        self.current_target = target
        table = self.query_one("#attempts", DataTable)
        table.clear()
        target_rows = [row for row in self.rows if row.get("target") == target]
        if self.failed_only:
            target_rows = [row for row in target_rows if not row.get("ok", False)]
        for row in target_rows:
            if row.get("fallback"):
                label = "fallback ok" if row.get("ok") else "fallback failed"
            else:
                label = "ok" if row.get("ok") else "failed"
            table.add_row(str(row.get("run", ""))[:8], str(row.get("attempt", "")),
                          f"{float(row.get('started', 0)):.2f}s", label,
                          str(row.get("error", "")), key=f"{row.get('run')}:{row.get('attempt')}:{row.get('at')}")
        self.update_summary()

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.data_table.id == "targets" and event.row_key is not None:
            self.show_target(str(event.row_key.value))

    def action_toggle_failed(self) -> None:
        self.failed_only = not self.failed_only
        if self.current_target is not None:
            self.show_target(self.current_target)
        self.update_summary()

    def action_reload(self) -> None:
        self.load_rows()

    def update_summary(self) -> None:
        attempts = sum(1 for row in self.rows if not row.get("fallback", False))
        runs = len({row.get("run") for row in self.rows if row.get("run") is not None})
        self.query_one("#summary", Static).update(
            f"{runs} run(s) · {attempts} tr(ies) · [f] failed only · [r] reload"
            + (" · failed only" if self.failed_only else "")
        )
