"""FakeProvider만 쓰므로 네트워크 · API 키 · 비용이 없다."""

from pathlib import Path

import pytest

from tcrew.cli import main
from tcrew.llm import FakeProvider, OpenAIProvider
from tcrew.models import CrewConfig, RoleConfig
from tcrew.pipeline import CrewConfigError, CrewPipeline, load_crew_config, parse_crew_config

CREW_YAML = Path(__file__).resolve().parent.parent / "crew.yaml"
QUESTION = "VPN 인증서 교체 공지를 써 줘"


def test_crew_yaml_defines_three_roles():
    config = load_crew_config(CREW_YAML)
    assert [r.name for r in config.roles] == ["writer", "reviewer", "editor"]
    assert all(r.system_prompt for r in config.roles)
    assert config.model == "gpt-4.1-mini"


def test_roles_run_in_order():
    provider = FakeProvider()
    result = CrewPipeline.from_yaml(CREW_YAML, provider).run(QUESTION)
    assert [c["role"] for c in provider.calls] == ["writer", "reviewer", "editor"]
    assert [s.role for s in result.steps] == ["writer", "reviewer", "editor"]
    assert result.ok and result.final_status == "ok"


def test_each_role_receives_its_own_system_prompt():
    config = load_crew_config(CREW_YAML)
    provider = FakeProvider()
    CrewPipeline(config, provider).run(QUESTION)
    assert [c["system_prompt"] for c in provider.calls] == [r.system_prompt for r in config.roles]


def test_outputs_are_passed_to_next_roles():
    provider = FakeProvider()
    result = CrewPipeline.from_yaml(CREW_YAML, provider).run(QUESTION)
    writer, reviewer, editor = result.steps

    # writer는 질문만 받는다 (Fake는 입력을 에코하므로 출력에도 질문이 들어 있다)
    assert QUESTION in writer.input
    assert "[writer의 출력]" not in writer.input

    # reviewer 입력에 writer의 출력이 그대로 들어 있다
    assert writer.output in reviewer.input

    # editor 입력에 writer와 reviewer의 출력이 모두 들어 있다
    assert writer.output in editor.input
    assert reviewer.output in editor.input

    # 에코 체인이라 마지막 출력에 앞 역할 이름이 모두 남는다
    assert "[editor]" in editor.output and "[reviewer]" in editor.output and "[writer]" in editor.output
    assert result.final_output == editor.output


def test_inputs_default_to_previous_role():
    class Const(FakeProvider):  # 에코하지 않고 역할별 고정 답을 돌려 준다
        def complete(self, role, system_prompt, user_input):
            super().complete(role, system_prompt, user_input)
            return f"OUT-{role}"

    config = CrewConfig(
        roles=(
            RoleConfig(name="a", system_prompt="A"),
            RoleConfig(name="b", system_prompt="B"),
            RoleConfig(name="c", system_prompt="C"),
        )
    )
    a, b, c = CrewPipeline(config, Const()).run("q").steps
    assert "OUT-a" not in a.input
    assert "OUT-a" in b.input
    assert "OUT-b" in c.input
    assert "OUT-a" not in c.input  # 바로 앞 역할만 받는다


def test_on_step_complete_called_per_step_in_order():
    seen = []
    CrewPipeline.from_yaml(CREW_YAML, FakeProvider(), on_step_complete=lambda s: seen.append(s.role)).run(QUESTION)
    assert seen == ["writer", "reviewer", "editor"]


def test_provider_error_stops_pipeline_and_hides_api_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-secret-1234567890")

    class Boom(FakeProvider):
        def complete(self, role, system_prompt, user_input):
            if role == "reviewer":
                raise RuntimeError("bad key sk-test-secret-1234567890")
            return super().complete(role, system_prompt, user_input)

    result = CrewPipeline.from_yaml(CREW_YAML, Boom()).run(QUESTION)
    assert [s.role for s in result.steps] == ["writer", "reviewer"]  # editor는 실행되지 않음
    assert result.final_status == "error" and not result.steps[-1].ok
    assert "sk-test-secret" not in result.steps[-1].output


@pytest.mark.parametrize(
    "data, message",
    [
        ({}, "roles"),
        ({"roles": []}, "roles"),
        ({"roles": [{"name": "a"}]}, "system_prompt"),
        ({"roles": [{"system_prompt": "x"}]}, "name"),
        ({"roles": [{"name": "a", "system_prompt": "x"}, {"name": "a", "system_prompt": "y"}]}, "겹칩니다"),
        ({"roles": [{"name": "a", "system_prompt": "x", "inputs": ["b"]}]}, "앞에 정의된"),
    ],
)
def test_invalid_config_is_rejected(data, message):
    with pytest.raises(CrewConfigError, match=message):
        parse_crew_config(data)


def test_missing_config_file_is_reported(tmp_path):
    with pytest.raises(CrewConfigError, match="없습니다"):
        load_crew_config(tmp_path / "nope.yaml")


def test_openai_provider_requires_env_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    from tcrew.llm import MissingApiKeyError

    with pytest.raises(MissingApiKeyError):
        OpenAIProvider().complete("writer", "sys", "hi")


def test_cli_plain_prints_roles_in_order(capsys, tmp_path):
    code = main([QUESTION, "--plain", "--provider", "fake", "--config", str(CREW_YAML), "--runs-dir", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    positions = [out.index(f"=== {name} ") for name in ("writer", "reviewer", "editor")]
    assert positions == sorted(positions)
    assert QUESTION in out


def test_cli_plain_requires_question(capsys):
    code = main(["--plain", "--provider", "fake"])
    assert code == 2
    assert "--plain에는 질문이 필요합니다" in capsys.readouterr().err

