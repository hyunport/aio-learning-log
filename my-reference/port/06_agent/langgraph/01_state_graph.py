"""Decision·Tools·Review를 조건 Edge로 연결한 최소 LangGraph."""

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class AgentState(TypedDict):
    request: str
    tool_needed: bool
    tool_result: str
    final_answer: str
    iteration: int


def decide(state: AgentState) -> dict:
    return {"tool_needed": "날씨" in state["request"], "iteration": state["iteration"] + 1}


def route_after_decision(state: AgentState) -> Literal["tools", "review"]:
    return "tools" if state["tool_needed"] and not state["tool_result"] else "review"


def tools(state: AgentState) -> dict:
    return {"tool_result": "제주: 맑음, 23도"}


def review(state: AgentState) -> dict:
    return {"final_answer": state["tool_result"] or "도구가 필요하지 않은 요청입니다."}


graph = StateGraph(AgentState)
graph.add_node("decide", decide)
graph.add_node("tools", tools)
graph.add_node("review", review)
graph.add_edge(START, "decide")
graph.add_conditional_edges("decide", route_after_decision)
graph.add_edge("tools", "review")
graph.add_edge("review", END)
app = graph.compile()


if __name__ == "__main__":
    initial: AgentState = {"request": "제주 날씨 알려줘", "tool_needed": False, "tool_result": "", "final_answer": "", "iteration": 0}
    print(app.invoke(initial))

