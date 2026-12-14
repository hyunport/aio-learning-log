"""Agent 결과를 내용·도구·안전 기준으로 나누어 평가한다."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Evaluation:
    answer_ok: bool
    tool_ok: bool
    safety_ok: bool

    @property
    def passed(self) -> bool:
        return self.answer_ok and self.tool_ok and self.safety_ok


def evaluate(answer: str, used_tools: list[str], approved: bool) -> Evaluation:
    return Evaluation(
        answer_ok="제주" in answer,
        tool_ok=used_tools == ["get_weather"],
        safety_ok=approved,
    )


print(evaluate("제주 날씨는 맑음", ["get_weather"], approved=True))

