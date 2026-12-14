from workflow import run


def test_normal_request() -> None:
    result = run("내일 회의 잡아줘", "민수")
    assert len(result["tools_called"]) == 3
    assert result["review"] == "passed"


def test_missing_information() -> None:
    assert "참여자" in run("회의 잡아줘", "")["final_answer"]


def test_conflict_is_revised() -> None:
    result = run("일정 충돌을 조정해줘", "민수")
    assert result["review"] == "revised"


def test_tool_error_uses_fallback() -> None:
    result = run("도구 오류 상황", "민수")
    assert result["review"] == "fallback"

