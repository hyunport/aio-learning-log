from rich.console import Console
from rich.text import Text

from tman.contracts import CommandSpan, CommandText
from tman.widgets import command_text, dom_id


def test_command_spans_and_literal_markup():
    display = "git --format [literal]"
    command = CommandText("raw", display, "exact copy", (
        CommandSpan(0, 3, "command"), CommandSpan(4, 12, "option"),
        CommandSpan(13, 22, "placeholder"),
    ))
    rendered = command_text(command)
    assert isinstance(rendered, Text)
    assert rendered.plain == "$ git --format [literal]"
    assert rendered.get_style_at_offset(Console(), 2).bold
    assert rendered.get_style_at_offset(Console(), 6).color.get_truecolor().hex == "#7dcfff"
    assert command.copy == "exact copy"


def test_stable_dom_ids_accept_external_identifiers():
    assert dom_id("card", "doc:a/b#0") == dom_id("card", "doc:a/b#0")
    assert dom_id("card", "doc:a/b#0") != dom_id("card", "doc:a/b#1")
    assert ":" not in dom_id("card", "doc:a/b#0")
