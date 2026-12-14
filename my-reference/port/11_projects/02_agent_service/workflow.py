"""Multi-tool과 Self-Reflection을 포함한 일정 조정 LangGraph."""

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class ScheduleState(TypedDict):
    request: str
    participant: str
    tools_called: list[str]
    tool_results: dict
    error_count: int
    iteration: int
    review: str
    final_answer: str


def decide(state: ScheduleState) -> dict:
    if not state["participant"]:
        return {"review": "missing_participant"}
    return {"review": "run_tools"}


def route_after_decide(state: ScheduleState) -> Literal["tools", "finish"]:
    return "tools" if state["review"] == "run_tools" else "finish"


def tools(state: ScheduleState) -> dict:
    called = ["get_schedule", "find_available_time", "create_message"]
    if "도구 오류" in state["request"]:
        return {"tools_called": called[:1], "error_count": state["error_count"] + 1, "review": "tool_error"}
    conflict = "충돌" in state["request"]
    return {
        "tools_called": called,
        "tool_results": {"conflict": conflict, "available": "15:00", "message": "15시 일정은 어떠세요?"},
        "review": "needs_review",
        "iteration": state["iteration"] + 1,
    }


def review(state: ScheduleState) -> dict:
    if state["error_count"]:
        return {"review": "fallback", "final_answer": "일정 도구 오류로 직접 확인이 필요합니다."}
    if state["tool_results"].get("conflict"):
        return {"review": "revised", "final_answer": "기존 일정과 충돌하여 15시를 제안합니다."}
    return {"review": "passed", "final_answer": state["tool_results"]["message"]}


def finish(state: ScheduleState) -> dict:
    if state["review"] == "missing_participant":
        return {"final_answer": "일정을 조정할 참여자 정보가 필요합니다."}
    return {}


graph = StateGraph(ScheduleState)
graph.add_node("decide", decide)
graph.add_node("tools", tools)
graph.add_node("review", review)
graph.add_node("finish", finish)
graph.add_edge(START, "decide")
graph.add_conditional_edges("decide", route_after_decide)
graph.add_edge("tools", "review")
graph.add_edge("review", END)
graph.add_edge("finish", END)
agent = graph.compile()


def run(request: str, participant: str) -> ScheduleState:
    initial: ScheduleState = {
        "request": request,
        "participant": participant,
        "tools_called": [],
        "tool_results": {},
        "error_count": 0,
        "iteration": 0,
        "review": "",
        "final_answer": "",
    }
    return agent.invoke(initial)

