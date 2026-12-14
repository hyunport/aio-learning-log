"""오류의 성격에 따라 다음 행동을 명시적으로 결정한다."""

from enum import Enum


class Action(str, Enum):
    RETRY = "retry"
    FALLBACK = "fallback"
    APPROVAL = "approval"
    STOP = "stop"


def decide(error_code: str) -> Action:
    return {
        "timeout": Action.RETRY,
        "rate_limit": Action.FALLBACK,
        "destructive_action": Action.APPROVAL,
    }.get(error_code, Action.STOP)

