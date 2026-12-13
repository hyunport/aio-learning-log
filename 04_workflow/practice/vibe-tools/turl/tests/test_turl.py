import asyncio
import json

import pytest
from textual.widgets import Input, RadioSet, Static, Switch, TextArea

from turl.app import TurlApp
from turl.client import extract_json, request


@pytest.fixture
async def endpoint():
    async def handle(reader, writer):
        try:
            headers = await reader.readuntil(b"\r\n\r\n")
            lines = headers.decode().split("\r\n")
            fields = dict(line.split(": ", 1) for line in lines[1:] if ": " in line)
            body = await reader.readexactly(int(fields.get("Content-Length", "0")))
            response = json.dumps({
                "request": lines[0], "headers": fields,
                "body": body.decode(),
            }, ensure_ascii=False).encode()
            status = "422 Unprocessable Entity" if "/error " in lines[0] else "200 OK"
            writer.write(
                f"HTTP/1.1 {status}\r\nContent-Length: {len(response)}\r\n"
                "Content-Type: application/json\r\nConnection: close\r\n\r\n".encode()
                + response
            )
            await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()

    server = await asyncio.start_server(handle, "127.0.0.1", 0)
    async with server:
        yield f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}"


@pytest.mark.parametrize("method", ["GET", "POST", "PUT", "DELETE"])
async def test_real_curl_json(endpoint, method):
    body = '{"title": "주간 팀 회의", "notes": "$(echo literal)"}'
    response = await request(endpoint, method, body, True)
    assert response.returncode == 0
    assert response.error == ""
    assert f"{method} / HTTP/1.1" in response.output
    data = json.loads(response.output.split("\r\n\r\n", 1)[1].split("\n\nHTTP status:")[0])
    assert data["body"] == body
    assert data["headers"]["Content-Type"] == "application/json"
    assert "HTTP status: 200" in response.output


async def test_http_error_still_shows_response(endpoint):
    response = await request(endpoint + "/error", "GET", "", False)
    assert "422 Unprocessable Entity" in response.output
    assert "HTTP status: 422" in response.output


async def test_plain_body(endpoint):
    response = await request(endpoint, "POST", "raw text & + 한글", False)
    assert "raw text & + 한글" in response.output
    assert "application/json\"" not in response.output


@pytest.mark.parametrize("url,body,json_mode", [
    ("", "", False), ("file:///etc/hosts", "", False),
    ("http://[broken", "", False), ("http://localhost", "{broken", True),
])
async def test_invalid_input(url, body, json_mode):
    with pytest.raises(ValueError):
        await request(url, "GET", body, json_mode)


async def test_keyboard_and_successful_request(endpoint):
    app = TurlApp()
    async with app.run_test(size=(100, 45)) as pilot:
        app.query_one("#url", Input).value = endpoint
        assert app.query_one("#methods", RadioSet).pressed_index == 0
        editor = app.query_one("#body", TextArea)
        editor.focus()
        await pilot.press("a", "ctrl+j", "b")
        assert editor.text == "a\nb"
        await pilot.press("enter")
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert editor.text == "a\nb"
        assert "HTTP status: 200" in app.query_one("#response", TextArea).text
        assert not app.sending


async def test_invalid_json_visible_in_ui(endpoint):
    app = TurlApp()
    async with app.run_test() as pilot:
        app.query_one("#url", Input).value = endpoint
        app.query_one("#json", Switch).value = True
        app.query_one("#body", TextArea).load_text("{bad")
        await pilot.press("enter")
        await app.workers.wait_for_complete()
        assert "Invalid JSON" in app.query_one("#response", TextArea).text
        assert str(app.query_one("#status", Static).render()) == "Request failed"
        assert not app.sending


def test_extract_json_success():
    sample = "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n{\"key\": \"value\"}\n\nHTTP status: 200\nTotal time: 0.12s\n"
    assert extract_json(sample) == '{\n  "key": "value"\n}'


def test_extract_json_non_json():
    sample = "HTTP/1.1 500 Internal Server Error\r\n\r\nInternal error\n\nHTTP status: 500\nTotal time: 0.01s\n"
    assert extract_json(sample) is None


async def test_ui_send_json_formats_json(endpoint):
    app = TurlApp()
    async with app.run_test(size=(100, 45)) as pilot:
        app.query_one("#url", Input).value = endpoint
        app.query_one("#json", Switch).value = True
        editor = app.query_one("#body", TextArea)
        editor.load_text('{"title": "회의"}')
        await pilot.press("enter")
        await app.workers.wait_for_complete()
        await pilot.pause()

        response_text = app.query_one("#response", TextArea).text
        # Should be valid parsed and formatted JSON without HTTP headers/status
        parsed = json.loads(response_text)
        assert "headers" in parsed
        assert "HTTP status:" not in response_text
        assert "HTTP/1.1 200" not in response_text
        assert not app.sending
