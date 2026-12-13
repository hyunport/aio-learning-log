"""Textual TUI for tcost: Prompts, Usage, and Compare tabs with hourly bar chart."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.widgets import DataTable, Footer, Header, Static, TabbedContent, TabPane

from tcost import prices as prices_mod
from tcost import workflow as workflow_mod


def _fmt_usd(val: float | None) -> str:
    if val is None:
        return "UNKNOWN"
    s = f"{val:.8f}".rstrip("0")
    if "." in s:
        whole, frac = s.split(".", 1)
        if len(frac) < 4:
            frac = frac.ljust(4, "0")
        return f"${whole}.{frac}"
    return f"${val:.4f}"


class TcostApp(App[None]):
    """Interactive TUI for inspecting prompt token costs, run usage, and model comparisons."""

    CSS = """
    Screen {
        layout: vertical;
    }
    #banner {
        padding: 0 1;
        background: $boost;
        color: $text;
        height: auto;
    }
    #warning-banner {
        padding: 0 1;
        background: $warning;
        color: $text;
        height: auto;
    }
    #usage-summary {
        padding: 1 1;
        background: $panel;
        height: auto;
    }
    .section-title {
        padding: 1 1 0 1;
        text-style: bold;
    }
    DataTable {
        height: 1fr;
    }
    #status-bar {
        padding: 0 1;
        background: $surface;
        color: $text-muted;
        height: 1;
        dock: bottom;
    }
    """

    BINDINGS = [
        Binding("r", "reload", "Reload"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(
        self,
        paths: Sequence[str | Path],
        prices_path: str | Path | None = None,
        out_tokens: int = 0,
    ) -> None:
        super().__init__()
        self.target_paths = [str(p) for p in paths]
        self.prices_path = prices_path
        self.out_tokens = out_tokens
        self.price_table: dict[str, Any] = {}
        self.scan_data: dict[str, Any] = {}

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("", id="banner")
        yield Static("", id="warning-banner")
        with TabbedContent(initial="tab-prompts"):
            with TabPane("Prompts", id="tab-prompts"):
                yield DataTable(id="prompts-table")
                yield Static(
                    "* 워크플로우 토큰은 고정 지시문(system prompt)만 계산합니다 (질문·FAQ는 실행 시 추가).",
                    id="prompts-note",
                )
            with TabPane("Usage", id="tab-usage"):
                with Vertical():
                    yield Static("", id="usage-summary")
                    yield Static("By Model", classes="section-title")
                    yield DataTable(id="usage-model-table")
                    yield Static("By User", classes="section-title")
                    yield DataTable(id="usage-user-table")
                    yield Static("By Hour (▁▂▃▄▅▆▇█)", classes="section-title")
                    yield DataTable(id="usage-hour-table")
            with TabPane("Compare", id="tab-compare"):
                yield DataTable(id="compare-table")
        yield Static("", id="status-bar")
        yield Footer()

    def on_mount(self) -> None:
        self._load_and_refresh()

    def action_reload(self) -> None:
        self._load_and_refresh()

    def _load_and_refresh(self) -> None:
        self.price_table = prices_mod.load(self.prices_path)
        self.scan_data = workflow_mod.scan_paths(
            self.target_paths,
            prices=self.price_table,
            out_tokens=self.out_tokens,
        )

        checked = self.price_table.get("checked") or "unverified"
        paths_label = " ".join(Path(p).name or p for p in self.target_paths)
        self.title = f"tcost · {paths_label} · prices {checked}"

        banner = self.query_one("#banner", Static)
        banner.update(
            f"tcost · {' '.join(self.target_paths)} · prices {checked} "
            f"({self.price_table.get('source', 'default')})"
        )

        warn_widget = self.query_one("#warning-banner", Static)
        warn_msg = prices_mod.warning(self.price_table)
        if warn_msg:
            warn_widget.update(warn_msg)
            warn_widget.display = True
        else:
            warn_widget.update("")
            warn_widget.display = False

        self._populate_prompts_table()
        self._populate_usage_tab()
        self._populate_compare_table()

        prompts_cnt = len(self.scan_data["prompt_items"])
        reports_cnt = self.scan_data["usage"]["reports"]
        skipped_cnt = self.scan_data["skipped_count"]
        status = self.query_one("#status-bar", Static)
        status.update(
            f"{prompts_cnt} prompt(s) · {reports_cnt} report(s) · "
            f"{skipped_cnt} skipped file(s) · [r] reload  [q] quit"
        )

    def _populate_prompts_table(self) -> None:
        table = self.query_one("#prompts-table", DataTable)
        table.clear(columns=True)
        models = list((self.price_table.get("models") or {}).keys())
        cols = ["prompt", "node_model", "tokens", "max_out"]
        for m in models:
            cols.append(f"{m} /1,000")
        table.add_columns(*cols)

        for item in self.scan_data["prompt_items"]:
            max_out_str = (
                str(item["max_completion_tokens"])
                if item.get("max_completion_tokens") is not None
                else "-"
            )
            row = [
                item["label"],
                item["model"],
                str(item["tokens"]),
                max_out_str,
            ]
            for m in models:
                mc = item["model_costs"].get(m, {})
                row.append(_fmt_usd(mc.get("cost_1000_usd", 0.0)))
            table.add_row(*row)

    def _populate_usage_tab(self) -> None:
        u = self.scan_data["usage"]
        summary_widget = self.query_one("#usage-summary", Static)
        summary_widget.update(
            f"Reports: {u['reports']} · Requests: {u['requests']} · Calls: {u['calls']} · "
            f"Skipped results: {u['skipped']}\n"
            f"Tokens: in {u['prompt_tokens']} / out {u['completion_tokens']} · "
            f"Total: {_fmt_usd(u['cost_usd'])} · Avg/request: {_fmt_usd(u['avg_usd'])} · "
            f"Monthly ({u['per_day']}/day × {u['days']}d): {_fmt_usd(u['projected_month_usd'])}"
        )

        m_table = self.query_one("#usage-model-table", DataTable)
        m_table.clear(columns=True)
        m_table.add_columns("model", "calls", "in_tokens", "out_tokens", "cost_usd")
        for m, row in u["by_model"].items():
            m_table.add_row(
                m,
                str(row["calls"]),
                str(row["prompt_tokens"]),
                str(row["completion_tokens"]),
                _fmt_usd(row["cost_usd"]),
            )

        u_table = self.query_one("#usage-user-table", DataTable)
        u_table.clear(columns=True)
        u_table.add_columns("user", "requests", "calls", "in_tokens", "out_tokens", "cost_usd")
        for usr, row in u["by_user"].items():
            u_table.add_row(
                usr,
                str(row["requests"]),
                str(row["calls"]),
                str(row["prompt_tokens"]),
                str(row["completion_tokens"]),
                _fmt_usd(row["cost_usd"]),
            )

        h_table = self.query_one("#usage-hour-table", DataTable)
        h_table.clear(columns=True)
        h_table.add_columns("hour", "bar", "requests", "calls", "cost_usd")
        bars = u.get("hour_bars") or {}
        for h, row in u["by_hour"].items():
            h_table.add_row(
                h,
                bars.get(h, "▁"),
                str(row["requests"]),
                str(row["calls"]),
                _fmt_usd(row["cost_usd"]),
            )

    def _populate_compare_table(self) -> None:
        table = self.query_one("#compare-table", DataTable)
        table.clear(columns=True)
        models = list((self.price_table.get("models") or {}).keys())
        if len(models) < 2:
            table.add_columns("info")
            table.add_row("Need at least 2 models in prices.json to compare.")
            return
        m_a, m_b = models[0], models[1]
        table.add_columns(
            "prompt",
            "tokens",
            f"{m_a} /1,000",
            f"{m_b} /1,000",
            "saving /1,000",
            "comparison",
        )
        for comp in self.scan_data["compare_items"]:
            table.add_row(
                comp["label"],
                str(comp["in_tokens"]),
                _fmt_usd(comp["cost_a_1000_usd"]),
                _fmt_usd(comp["cost_b_1000_usd"]),
                _fmt_usd(comp["saving_1000_usd"]),
                comp["summary"],
            )
