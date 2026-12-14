"""위험 작업을 즉시 실행하지 않고 승인 대기 상태로 저장한다."""

from dataclasses import dataclass
from enum import Enum


class Risk(str, Enum):
    LOW = "low"
    HIGH = "high"


@dataclass
class PendingAction:
    name: str
    arguments: dict
    risk: Risk
    approved: bool = False


def execute(action: PendingAction) -> str:
    if action.risk == Risk.HIGH and not action.approved:
        return "approval_required"
    return f"executed:{action.name}"


action = PendingAction("cancel_booking", {"booking_id": "B-100"}, Risk.HIGH)
print(execute(action))
action.approved = True
print(execute(action))

