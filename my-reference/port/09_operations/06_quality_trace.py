"""실행 Trace와 평가 점수를 함께 저장할 형태를 정의한다."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class QualityTrace:
    trace_id: str
    answer_score: float
    tool_score: float
    latency_ms: float
    error: str | None = None

    def as_event(self) -> dict:
        return {"event": "quality_evaluation", **asdict(self)}

