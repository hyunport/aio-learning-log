"""Textual viewer for already masked findings."""

from __future__ import annotations

from pathlib import Path

from textual import work
from textual.app import App, ComposeResult
from textual.widgets import DataTable, Footer, Header, Static

from .engine import Finding, ScanReport, folder_env_values, preview, scan_folder


class TScanApp(App[None]):
    TITLE = "tscan"
    BINDINGS = [("q", "quit", "Quit"), ("r", "rescan", "Rescan")]
    CSS = """
    #status { height: 3; padding: 1; }
    #results { height: 2fr; }
    #preview { height: 1fr; border: solid $accent; padding: 1; overflow: auto; }
    """

    def __init__(self, folder: Path) -> None:
        super().__init__()
        self.folder = folder.resolve()
        self.findings: list[Finding] = []
        self.env_values: tuple[str, ...] = ()

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("Scanning…", id="status")
        yield DataTable(id="results")
        yield Static("Select a finding to preview masked context.", id="preview")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#results", DataTable)
        table.add_columns("Kind", "File", "Line", "Masked value")
        table.cursor_type = "row"
        self._scan()

    @work(thread=True, exclusive=True)
    def _scan(self) -> None:
        try:
            report = scan_folder(self.folder)
            values = folder_env_values(self.folder)
        except (OSError, ValueError):
            self.call_from_thread(self._show_error)
            return
        self.call_from_thread(self._show_report, report, values)

    def _show_error(self) -> None:
        self.query_one("#status", Static).update("Scan failed")

    def _show_report(self, report: ScanReport, values: tuple[str, ...]) -> None:
        self.findings = report.findings
        self.env_values = values
        self.query_one("#status", Static).update(
            f"Files {report.scanned} · Findings {len(report.findings)} · Skipped {report.skipped}"
        )
        table = self.query_one("#results", DataTable)
        table.clear()
        for index, item in enumerate(report.findings):
            table.add_row(item.kind, item.path, str(item.line), item.masked, key=str(index))
        self.query_one("#preview", Static).update("Select a finding to preview masked context.")

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.row_key is None:
            return
        index = int(event.row_key.value)
        if index >= len(self.findings):
            return
        lines = preview(self.folder, self.findings[index], self.env_values)
        self.query_one("#preview", Static).update("\n".join(lines) or "Preview unavailable")

    def action_rescan(self) -> None:
        self.query_one("#status", Static).update("Scanning…")
        self._scan()


def run_tui(folder: Path) -> None:
    TScanApp(folder).run()
