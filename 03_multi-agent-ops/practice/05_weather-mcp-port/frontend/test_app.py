from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_weather_page_renders_without_backend() -> None:
    page = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run(timeout=15)
    assert not page.exception
    assert page.title[0].value == "Weather MCP Deployment Project"
