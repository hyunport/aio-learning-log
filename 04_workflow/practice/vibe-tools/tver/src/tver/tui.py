"""Interactive browser for saved workflow versions."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer, Header, Label, ListItem, ListView, Static, Tree

from .engine import Change, format_change, load, summary
from .operations import compare_with_renames
from .store import Store, Version


class TverApp(App):
    TITLE = "tver"
    BINDINGS = [("s", "save", "Save current file"), ("q", "quit", "Quit")]
    CSS = """
    #body { height: 1fr; }
    #versions { width: 38%; border: solid $accent; }
    #changes { width: 62%; border: solid $accent; }
    #detail { height: 12; border: solid $accent; overflow-y: auto; }
    #status { height: 1; }
    """

    def __init__(self, file: Path, store: Store):
        super().__init__()
        self.file = file
        self.store = store
        self.history: list[Version] = []

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical():
            yield Label(f"{self.file.name} · {self.store.path}", id="status")
            with Horizontal(id="body"):
                yield ListView(id="versions")
                yield Tree("Changes", id="changes")
            yield Static("Select a version and a change to see details.", id="detail")
        yield Footer()

    def on_mount(self) -> None:
        self.refresh_versions()

    def refresh_versions(self) -> None:
        self.history = self.store.versions(self.file.name)
        versions = self.query_one("#versions", ListView)
        versions.clear()
        for version in self.history:
            versions.append(ListItem(Label(f"{version.rev}  {version.date[:16]}\n{version.message}")))
        if self.history:
            versions.index = 0
            self.show_version(0)
        else:
            self.query_one("#changes", Tree).clear()
            self.query_one("#detail", Static).update("No versions yet. Press s to save the current file.")

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if event.index is not None:
            self.show_version(event.index)

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        if event.list_view.index is not None:
            self.show_version(event.list_view.index)

    def show_version(self, index: int) -> None:
        if index < 0 or index >= len(self.history):
            return
        version = self.history[index]
        newer = self.store.get(version.rev, self.file.name)
        older = self.store.get(self.history[index + 1].rev, self.file.name) if index + 1 < len(self.history) else {"nodes": [], "connections": {}}
        changes = compare_with_renames(older, newer)
        tree = self.query_one("#changes", Tree)
        tree.clear()
        tree.root.set_label(f"{version.rev} · {summary(changes)}")
        grouped: dict[str, list[Change]] = defaultdict(list)
        for change in changes:
            grouped[change.node].append(change)
        for name, items in grouped.items():
            branch = tree.root.add(name)
            for change in items:
                branch.add_leaf(f"[{change.category}] {change.op} {change.key}", data=change)
            branch.expand()
        tree.root.expand()
        self.query_one("#detail", Static).update("Select a change for before and after values.")

    def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
        change = event.node.data
        if isinstance(change, Change):
            self.query_one("#detail", Static).update(format_change(change))

    def action_save(self) -> None:
        try:
            saved, message = self.store.save(load(self.file), self.file.name)
            self.notify(message)
            if saved:
                self.refresh_versions()
        except (OSError, ValueError, KeyError) as exc:
            self.notify(f"Save failed: {exc}", severity="error")
