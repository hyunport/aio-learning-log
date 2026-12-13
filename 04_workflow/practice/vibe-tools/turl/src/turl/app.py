"""Interactive terminal interface."""

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import (
    Button, Footer, Header, Input, Label, RadioButton, RadioSet,
    Static, Switch, TextArea,
)

from .client import extract_json, request


class BodyEditor(TextArea):
    BINDINGS = [Binding("ctrl+j", "newline", "New line")]

    def action_newline(self) -> None:
        self.insert("\n")


class TurlApp(App):
    TITLE = "Turl"
    SUB_TITLE = "HTTP requests with curl"
    BINDINGS = [
        Binding("enter", "send", "Send request", priority=True),
        Binding("ctrl+q", "quit", "Quit", priority=True),
    ]
    CSS = """
    Screen { layout: vertical; }
    #form { height: 1fr; padding: 0 2; }
    Label { margin-top: 1; }
    #methods { layout: horizontal; height: 3; padding: 0; }
    RadioButton { margin-right: 2; }
    #json-row { height: 3; align-vertical: middle; }
    #json-row Label { margin: 0 1 0 0; width: auto; }
    #body { height: 8; min-height: 4; }
    #send { margin-top: 1; }
    #status { height: auto; min-height: 1; margin-top: 1; }
    #response { height: 1fr; min-height: 8; margin-bottom: 1; }
    """

    def __init__(self) -> None:
        super().__init__()
        self.sending = False

    def compose(self) -> ComposeResult:
        yield Header()
        with VerticalScroll(id="form"):
            yield Label("URL")
            yield Input(placeholder="http://localhost:5678/webhook/66-agy", id="url")
            yield Label("HTTP method (use Space to select)")
            with RadioSet(id="methods"):
                for method in ("GET", "POST", "PUT", "DELETE"):
                    yield RadioButton(method, value=method == "GET")
            with Horizontal(id="json-row"):
                yield Label("Send JSON")
                yield Switch(value=False, id="json")
            yield Label("Body (Ctrl+J: new line / Enter: send)")
            yield BodyEditor(id="body", show_line_numbers=True)
            yield Button("Send request", variant="primary", id="send")
            yield Static("Ready", id="status", markup=False)
            yield Label("Response")
            yield TextArea(id="response", read_only=True, soft_wrap=True)
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#url", Input).focus()

    @on(Button.Pressed, "#send")
    def send_clicked(self) -> None:
        self.action_send()

    def action_send(self) -> None:
        if self.sending:
            return
        self.sending = True
        self.query_one("#send", Button).disabled = True
        self.query_one("#status", Static).update("Sending request…")
        self.query_one("#response", TextArea).load_text("")
        methods = ("GET", "POST", "PUT", "DELETE")
        self.send_request(
            self.query_one("#url", Input).value,
            methods[self.query_one("#methods", RadioSet).pressed_index],
            self.query_one("#body", TextArea).text,
            self.query_one("#json", Switch).value,
        )

    @work(exclusive=True)
    async def send_request(self, url: str, method: str, body: str, send_json: bool) -> None:
        try:
            result = await request(url, method, body, send_json)
            output = result.output
            if send_json:
                json_part = extract_json(result.output)
                if json_part is not None:
                    output = json_part
            if result.error:
                output += f"\n\n{result.error}"
            self.query_one("#response", TextArea).load_text(output)
            status = "Completed" if result.returncode == 0 else f"curl failed (exit {result.returncode})"
            self.query_one("#status", Static).update(status)
        except (ValueError, OSError, TimeoutError) as exc:
            self.query_one("#status", Static).update("Request failed")
            self.query_one("#response", TextArea).load_text(str(exc))
        finally:
            self.sending = False
            self.query_one("#send", Button).disabled = False


def main() -> None:
    TurlApp().run()


if __name__ == "__main__":
    main()
