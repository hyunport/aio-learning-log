import asyncio
import json
from pathlib import Path

from textual.widgets import Static, Tree

from tflow import main
from tflow.explainer import (
    NO_KEY_MESSAGE,
    ExplanationCache,
    FakeExplainer,
    OpenAIExplainer,
    build_context,
    build_prompt,
    compute_node_cache_key,
    sanitize,
)
from tflow.models import Node
from tflow.parser import parse_workflow, parse_workflow_data
from tflow.tui import TflowApp, format_node_detail

FIX = Path(__file__).parent / "fixtures"
SECRET = "sk-abcdefghijklmnop1234567890"


def _secret_workflow():
    raw = {
        "name": "secret wf",
        "nodes": [
            {"name": "Hook", "type": "n8n-nodes-base.webhook", "parameters": {"path": "x"}},
            {
                "name": "Call",
                "type": "n8n-nodes-base.httpRequest",
                "parameters": {
                    "url": "http://api",
                    "apiKey": SECRET,
                    "headerParameters": {"parameters": [{"name": "Authorization", "value": f"Bearer {SECRET}"}]},
                    "body": f"key={SECRET}",
                },
                "credentials": {"httpHeaderAuth": {"id": "1", "name": "TOPSECRETCRED"}},
            },
        ],
        "connections": {"Hook": {"main": [[{"node": "Call", "type": "main", "index": 0}]]}},
    }
    return parse_workflow_data(raw)


# ---------------------------------------------------------------- explainer

def test_sanitize_removes_secrets():
    wf = _secret_workflow()
    node = wf.nodes["Call"]
    blob = json.dumps(build_context(node, wf), ensure_ascii=False) + build_prompt(node, wf)
    assert SECRET not in blob
    assert "TOPSECRETCRED" not in blob and "credential" not in blob.lower()
    assert "apiKey" not in blob
    assert "http://api" in blob  # 일반 설정은 유지
    assert sanitize({"token": "x", "a": 1}) == {"a": 1}


def test_fake_explainer_prompt_has_no_secret():
    wf = _secret_workflow()
    fake = FakeExplainer()
    fake.explain(wf.nodes["Call"], wf)
    assert fake.calls == 1 and SECRET not in fake.prompts[0]


def test_cache_hit_calls_llm_once():
    wf = parse_workflow(FIX / "it-agent.json")
    fake = FakeExplainer()
    node = wf.nodes["IT help agent"]
    first, second = fake.explain(node, wf), fake.explain(node, wf)
    assert first == second and first.startswith("하는 일: ") and fake.calls == 1
    fake.explain(wf.nodes["Check answer"], wf)
    assert fake.calls == 2


def test_cache_key_changes_with_content():
    wf = parse_workflow(FIX / "it-agent.json")
    node = wf.nodes["Check answer"]
    k1 = compute_node_cache_key(node, wf)
    changed = Node(node.name, node.node_type, parameters={**node.parameters, "jsCode": "// changed"})
    assert compute_node_cache_key(changed, wf) != k1
    assert compute_node_cache_key(node, wf) == k1


def test_disk_cache_persists(tmp_path):
    wf = parse_workflow(FIX / "meeting-agent.json")
    path = tmp_path / "c" / "explanations.json"
    a = FakeExplainer(cache=ExplanationCache(path))
    a.explain(wf.nodes["Build report"], wf)
    b = FakeExplainer(cache=ExplanationCache(path))
    b.explain(wf.nodes["Build report"], wf)
    assert a.calls == 1 and b.calls == 0
    assert SECRET not in path.read_text(encoding="utf-8")


def test_no_key_is_safe(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    wf = parse_workflow(FIX / "meeting-agent.json")
    ex = OpenAIExplainer(cache=ExplanationCache(tmp_path / "c.json"))
    assert ex.explain(wf.nodes["Build report"], wf) == NO_KEY_MESSAGE
    assert len(ex.cache) == 0  # 폴백은 캐시하지 않는다


def test_llm_error_is_safe():
    wf = parse_workflow(FIX / "meeting-agent.json")
    fake = FakeExplainer(fail=RuntimeError(f"boom {SECRET}"))
    out = fake.explain(wf.nodes["Build report"], wf)
    assert out.startswith("하는 일: (") and SECRET not in out and "RuntimeError" in out
    assert len(fake.cache) == 0


def test_openai_explainer_with_fake_client(tmp_path):
    class _Msg:
        content = "웹훅으로 받은 값을 검사합니다."

    class _Resp:
        choices = [type("C", (), {"message": _Msg()})()]

    class _Client:
        calls = 0
        kwargs = None

        class chat:  # noqa: N801
            class completions:  # noqa: N801
                @staticmethod
                def create(**kw):
                    _Client.calls += 1
                    _Client.kwargs = kw
                    return _Resp()

    wf = _secret_workflow()
    ex = OpenAIExplainer(cache=ExplanationCache(tmp_path / "c.json"), client=_Client())
    assert ex.explain(wf.nodes["Call"], wf) == "하는 일: 웹훅으로 받은 값을 검사합니다."
    ex.explain(wf.nodes["Call"], wf)
    assert _Client.calls == 1
    assert SECRET not in json.dumps(_Client.kwargs["messages"], ensure_ascii=False)


# ---------------------------------------------------------------- TUI

def _run(coro):
    return asyncio.run(coro)


def _detail_text(app: TflowApp) -> str:
    return str(app.query_one("#detail", Static).render())


def test_tui_tree_detail_quit(tmp_path):
    wf = parse_workflow(FIX / "it-agent.json")
    fake = FakeExplainer()

    async def go():
        app = TflowApp(wf, FIX / "it-agent.json", explainer=fake)
        async with app.run_test(size=(140, 40)) as pilot:
            await pilot.pause()
            tree = app.query_one("#tree", Tree)
            labels = []

            def walk(n):
                labels.append(str(n.label))
                for c in n.children:
                    walk(c)

            walk(tree.root)
            joined = "\n".join(labels)
            assert "(true)" in joined and "(false)" in joined
            assert "◇ model" in joined and "◇ tool" in joined and "↩" in joined
            assert app.query_one("#warnings").display is False

            # 첫 노드(webhook)로 이동하면 상세가 갱신된다
            await pilot.press("down")
            await pilot.pause()
            await app.workers.wait_for_complete()
            await pilot.pause()
            text = _detail_text(app)
            assert "IT question webhook" in text and "httpMethod: POST" in text and "path: it-agent" in text
            assert "하는 일" in text and "역할을 합니다" in text
            await pilot.press("q")
        return True

    assert _run(go())


def test_tui_warning_banner_and_markdown_key(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    src = tmp_path / "broken.json"
    src.write_text((FIX / "broken.json").read_text(encoding="utf-8"), encoding="utf-8")
    wf = parse_workflow(src)

    async def go():
        app = TflowApp(wf, src, explainer=FakeExplainer())
        async with app.run_test(size=(140, 40)) as pilot:
            await pilot.pause()
            banner = app.query_one("#warnings")
            assert banner.display is True and banner.has_class("error")
            assert "NonExistentNode" in str(banner.render()) and "OrphanNode" in str(banner.render())
            await pilot.press("m")
            await pilot.pause()
            assert (tmp_path / "broken.json.md").exists()
            await pilot.press("q")
        return True

    assert _run(go())
    assert "```mermaid" in (tmp_path / "broken.json.md").read_text(encoding="utf-8")


def test_detail_agent_lists_model_and_tools():
    wf = parse_workflow(FIX / "it-agent.json")
    text = format_node_detail(wf.nodes["IT help agent"], wf)
    assert "OpenAI chat model" in text and "Search FAQ" in text and "Get ticket" in text


# ---------------------------------------------------------------- CLI

def test_cli_modes(monkeypatch, capsys, tmp_path):
    monkeypatch.chdir(tmp_path)
    launched = []
    monkeypatch.setattr("tflow.tui.TflowApp.run", lambda self, *a, **k: launched.append(self.workflow.name))
    monkeypatch.setattr("sys.stdin.isatty", lambda: True, raising=False)
    monkeypatch.setattr("sys.stdout.isatty", lambda: True, raising=False)
    f = str(FIX / "it-agent.json")

    assert main([f]) == 0 and launched == ["68 IT agent (from day 67)"]
    assert capsys.readouterr().out == ""

    assert main([f, "--text"]) == 0 and len(launched) == 1
    assert "(true) Has user?" in capsys.readouterr().out

    out_md = tmp_path / "it-agent.json.md"
    assert main([f, "--md"]) == 0 and len(launched) == 1
    out = capsys.readouterr().out
    assert "Has question?" in out and "마크다운 생성" in out and out_md.exists()
    (FIX / "it-agent.json.md").unlink(missing_ok=True)
