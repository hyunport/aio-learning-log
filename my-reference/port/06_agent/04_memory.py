"""실행 중 상태와 사용자 장기 정보를 서로 다른 객체로 관리한다."""

from dataclasses import dataclass, field


@dataclass
class RunState:
    messages: list[dict] = field(default_factory=list)
    tool_results: list[dict] = field(default_factory=list)


@dataclass
class UserMemory:
    user_id: str
    preferences: dict[str, str] = field(default_factory=dict)


state = RunState(messages=[{"role": "user", "content": "조용한 호텔"}])
memory = UserMemory(user_id="user-1", preferences={"room": "금연"})
print(state, memory)

