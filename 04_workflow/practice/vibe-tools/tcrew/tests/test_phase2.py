"""2단계: 검토 판정(PASS/FIX), 1회 고쳐 쓰기, Fail-Closed, 실행 기록. FakeProvider만 쓴다."""

import json
from pathlib import Path

import pytest

from tcrew.cli import main
from tcrew.llm import FakeProvider
from tcrew.models import CrewConfig, RoleConfig
from tcrew.pipeline import CrewPipeline, load_crew_config
from tcrew.review import parse_review

CREW_YAML = Path(__file__).resolve().parent.parent / "crew.yaml"
QUESTION = "VPN 인증서 교체 공지를 써 줘"


def roles_called(provider: FakeProvider) -> list[str]:
    return [c["role"] for c in provider.calls]


def run(responses, **kwargs):
    provider = FakeProvider(responses)
    result = CrewPipeline.from_yaml(CREW_YAML, provider, **kwargs).run(QUESTION)
    return provider, result


# ---- 시나리오 1~4 -------------------------------------------------------------


def test_1_pass_runs_to_the_end_without_revision():
    provider, result = run({"writer": "초안1", "reviewer": "PASS\n좋습니다", "editor": "최종본"})
    assert roles_called(provider) == ["writer", "reviewer", "editor"]
    reviewer = result.steps[1]
    assert reviewer.passed is True and reviewer.decision == "PASS"
    assert result.ok and not result.halted and result.final_status == "ok"
    assert result.final_output == "최종본"


def test_2_fix_then_pass_runs_five_calls_and_editor():
    provider, result = run(
        {
            "writer": ["초안1", "초안2"],
            "reviewer": ["FIX\n날짜가 빠졌습니다", "PASS\n좋아졌습니다"],
            "editor": "최종본",
        }
    )
    assert roles_called(provider) == ["writer", "reviewer", "writer#2", "reviewer#2", "editor"]
    assert [s.decision for s in result.steps] == [None, "FIX", None, "PASS", None]
    assert result.ok and not result.halted
    # editor는 고친 초안과 마지막 검토를 받는다
    editor_input = result.steps[-1].input
    assert "초안2" in editor_input and "초안1" not in editor_input
    assert "좋아졌습니다" in editor_input and "날짜가 빠졌습니다" not in editor_input


def test_2b_rewrite_gets_question_previous_draft_and_feedback():
    provider, _ = run({"writer": ["초안1", "초안2"], "reviewer": ["FIX\n날짜가 빠졌습니다", "PASS"], "editor": "x"})
    rewrite_input = provider.calls[2]["input"]
    assert provider.calls[2]["role"] == "writer#2"
    assert QUESTION in rewrite_input
    assert "초안1" in rewrite_input
    assert "날짜가 빠졌습니다" in rewrite_input
    assert provider.calls[2]["system_prompt"] == provider.calls[0]["system_prompt"]  # 같은 작성자 지시문
    assert "초안2" in provider.calls[3]["input"]  # 재검토는 고친 초안을 본다


def test_3_keeps_failing_halts_after_four_calls():
    provider, result = run({"writer": ["초안1", "초안2"], "reviewer": "FIX\n여전히 문제"})
    assert roles_called(provider) == ["writer", "reviewer", "writer#2", "reviewer#2"]
    assert "editor" not in roles_called(provider)
    assert result.halted is True and result.ok is False and result.final_status == "halted"
    assert result.steps[-1].passed is False and result.steps[-1].decision == "FIX"
    assert result.final_output == ""


def test_3b_max_revisions_zero_halts_at_first_fix():
    provider = FakeProvider({"writer": "초안1", "reviewer": "FIX"})
    config = load_crew_config(CREW_YAML)
    config = CrewConfig(roles=config.roles, model=config.model, max_revisions=0)
    result = CrewPipeline(config, provider).run(QUESTION)
    assert roles_called(provider) == ["writer", "reviewer"]
    assert result.halted


def test_3c_max_revisions_two_allows_two_rewrites():
    provider = FakeProvider({"writer": "초안", "reviewer": "FIX"})
    config = load_crew_config(CREW_YAML)
    config = CrewConfig(roles=config.roles, model=config.model, max_revisions=2)
    result = CrewPipeline(config, provider).run(QUESTION)
    assert roles_called(provider) == ["writer", "reviewer", "writer#2", "reviewer#2", "writer#3", "reviewer#3"]
    assert result.halted


def test_4_ambiguous_review_is_fail_closed():
    provider, result = run({"writer": "초안", "reviewer": "좋아 보이긴 한데... 잘 모르겠네요", "editor": "x"})
    first_review = result.steps[1]
    assert first_review.passed is False and first_review.decision == "UNKNOWN"
    # 통과로 치지 않으므로 editor 전에 고쳐 쓰기를 거치고, 계속 모호하면 멈춘다
    assert roles_called(provider) == ["writer", "reviewer", "writer#2", "reviewer#2"]
    assert result.halted and not result.ok


def test_reviewer_without_writer_halts_instead_of_passing():
    config = CrewConfig(roles=(RoleConfig(name="reviewer", system_prompt="r", kind="reviewer"), RoleConfig(name="editor", system_prompt="e")))
    provider = FakeProvider({"reviewer": "FIX"})
    result = CrewPipeline(config, provider).run("q")
    assert roles_called(provider) == ["reviewer"]
    assert result.halted


def test_provider_error_during_revision_is_error_not_halt():
    class Boom(FakeProvider):
        def complete(self, role, system_prompt, user_input):
            if role == "writer#2":
                raise RuntimeError("boom")
            return super().complete(role, system_prompt, user_input)

    provider = Boom({"writer": "초안", "reviewer": "FIX"})
    result = CrewPipeline.from_yaml(CREW_YAML, provider).run(QUESTION)
    assert result.final_status == "error" and not result.halted
    assert result.steps[-1].role == "writer#2" and result.steps[-1].status == "error"


# ---- 판정기 -------------------------------------------------------------------


@pytest.mark.parametrize(
    "text, expected",
    [
        ("PASS", (True, "PASS")),
        ("pass\n근거", (True, "PASS")),
        ("Pass: 좋습니다", (True, "PASS")),
        ("PASS입니다", (True, "PASS")),
        ("**PASS**\n근거", (True, "PASS")),
        ("\n\n  PASS", (True, "PASS")),
        ("FIX", (False, "FIX")),
        ("fix\n날짜 누락", (False, "FIX")),
        ("FIX: 고칠 곳", (False, "FIX")),
        ("", (False, "UNKNOWN")),
        ("   \n  ", (False, "UNKNOWN")),
        ("좋아 보이긴 한데...", (False, "UNKNOWN")),
        ("PASSED", (False, "UNKNOWN")),
        ("FIXME", (False, "UNKNOWN")),
        ("PASS or FIX?", (False, "UNKNOWN")),
        ("검토 결과: PASS", (False, "UNKNOWN")),  # 첫 줄이 PASS로 시작하지 않음
        ("음, 잘 모르겠네요\nPASS", (False, "UNKNOWN")),  # 둘째 줄의 PASS는 보지 않음
    ],
)
def test_parse_review(text, expected):
    assert parse_review(text) == expected


# ---- 시나리오 5: 실행 기록 ------------------------------------------------------


def test_5_run_log_is_written_with_required_fields(tmp_path):
    runs = tmp_path / "runs"
    provider, result = run(
        {"writer": ["초안1", "초안2"], "reviewer": ["FIX\n문제", "PASS"], "editor": "최종본"}, runs_dir=runs
    )
    files = sorted(runs.glob("run-*.json"))
    assert len(files) == 1 and result.log_path == str(files[0])
    record = json.loads(files[0].read_text(encoding="utf-8"))

    for key in ("timestamp", "question", "ok", "halted", "final_status", "roles", "steps"):
        assert key in record
    assert record["question"] == QUESTION
    assert record["ok"] is True and record["halted"] is False
    assert record["roles"] == ["writer", "reviewer", "writer#2", "reviewer#2", "editor"]
    assert [s["role"] for s in record["steps"]] == record["roles"]
    for s in record["steps"]:
        for key in ("role", "input", "output", "elapsed_sec", "status", "passed", "decision"):
            assert key in s
    assert record["steps"][1]["decision"] == "FIX" and record["steps"][1]["passed"] is False
    assert record["steps"][3]["decision"] == "PASS" and record["steps"][3]["passed"] is True


def test_5b_halted_run_is_also_logged(tmp_path):
    _, result = run({"writer": "초안", "reviewer": "FIX"}, runs_dir=tmp_path)
    record = json.loads(Path(result.log_path).read_text(encoding="utf-8"))
    assert record["halted"] is True and record["ok"] is False and record["final_status"] == "halted"
    assert "editor" not in record["roles"]


def test_5c_log_never_contains_api_key(tmp_path, monkeypatch):
    secret = "sk-test-secret-1234567890"
    monkeypatch.setenv("OPENAI_API_KEY", secret)
    _, result = run({"writer": f"키는 {secret}", "reviewer": "PASS", "editor": "x"}, runs_dir=tmp_path)
    assert secret not in Path(result.log_path).read_text(encoding="utf-8")


def test_5d_same_second_logs_do_not_overwrite(tmp_path):
    paths = {run({"writer": "a", "reviewer": "PASS", "editor": "b"}, runs_dir=tmp_path)[1].log_path for _ in range(3)}
    assert len(paths) == 3 and len(list(tmp_path.glob("run-*.json"))) == 3


def test_no_runs_dir_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _, result = run({"writer": "a", "reviewer": "PASS", "editor": "b"})
    assert result.log_path is None and not (tmp_path / "runs").exists()


# ---- CLI ----------------------------------------------------------------------


def test_cli_prints_decision_and_log_path(tmp_path, capsys):
    code = main(["테스트 질문", "--plain", "--provider", "fake", "--config", str(CREW_YAML), "--runs-dir", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    assert "[PASS]" in out
    assert "기록: " in out and str(tmp_path) in out
    assert len(list(tmp_path.glob("run-*.json"))) == 1
