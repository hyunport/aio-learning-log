"""전체 대화 대신 다음 역할에 필요한 최소 Context와 소유권을 전달한다."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Handoff:
    task_id: str
    from_agent: str
    to_agent: str
    objective: str
    facts: tuple[str, ...]
    owner: str
    status: str = "requested"


def accept(handoff: Handoff, agent: str) -> Handoff:
    if handoff.to_agent != agent:
        raise PermissionError("지정되지 않은 Agent는 Handoff를 받을 수 없습니다.")
    if handoff.status != "requested":
        raise ValueError("이미 처리된 Handoff입니다.")
    return replace(handoff, owner=agent, status="accepted")


def reject(handoff: Handoff, agent: str, reason: str) -> dict:
    if handoff.to_agent != agent:
        raise PermissionError("지정되지 않은 Agent입니다.")
    return {"task_id": handoff.task_id, "status": "rejected", "reason": reason, "owner": handoff.owner}

