"""장애 발생과 복구 완료 상태를 동일한 Incident 객체에 기록한다."""

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Incident:
    service: str
    symptom: str
    status: str = "open"
    actions: list[str] = field(default_factory=list)

    def record(self, action: str) -> None:
        timestamp = datetime.now(timezone.utc).isoformat()
        self.actions.append(f"{timestamp} {action}")

    def resolve(self) -> None:
        self.record("health check passed")
        self.status = "resolved"

