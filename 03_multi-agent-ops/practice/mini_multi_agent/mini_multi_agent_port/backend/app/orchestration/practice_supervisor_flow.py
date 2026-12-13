"""검증된 State를 따라 수업 프로젝트 가이드 Worker를 감독한다."""

from pydantic import ValidationError

from app.agents.registry import get_agent
from app.agents.runtime import run_agent
from app.observability.tracker import RunTracker
from app.orchestration.practice_guide_flow import (
    _verify_guide,
    _verify_mapping,
    _verify_required_items,
)
from app.schemas.contracts import (
    PracticeGuideRequest,
    PracticeGuideResult,
    ProjectMappingResult,
    ProjectRequirementResult,
)
from app.schemas.practice_supervisor import PracticeSupervisorDecision


WORKER_PLAN = (
    "project_requirement_agent",
    "project_mapping_agent",
    "practice_guide_agent",
)
WORKER_CONTRACTS = (
    ProjectRequirementResult,
    ProjectMappingResult,
    PracticeGuideResult,
)
MAX_LLM_CALLS = 7  # Supervisor 4회 + Worker 3회


def _expected_next(state: dict[str, object]) -> str:
    completed = state["completed_agents"]
    if len(completed) < len(WORKER_PLAN):
        return WORKER_PLAN[len(completed)]
    guide = PracticeGuideResult.model_validate(state["outputs"][WORKER_PLAN[-1]])
    return "finish" if guide.ready_for_implementation else "request_human_decision"


def _worker_context(request: PracticeGuideRequest, state: dict[str, object], agent_id: str) -> dict[str, object]:
    outputs = state["outputs"]
    if agent_id == WORKER_PLAN[0]:
        return {
            "required_practice_items": request.required_practice_items,
            "oral_project_description": request.oral_project_description,
        }
    if agent_id == WORKER_PLAN[1]:
        return {
            "requirements": outputs[WORKER_PLAN[0]],
            "project_structure": request.project_structure,
            "decided_ideas": request.decided_ideas,
            "mock_reference_is_not_project_evidence": True,
        }
    return {
        "requirements": outputs[WORKER_PLAN[0]],
        "project_mapping": outputs[WORKER_PLAN[1]],
        "student_question": request.student_question,
    }


def _verify_worker(
    agent_id: str,
    payload: dict[str, object],
    request: PracticeGuideRequest,
    state: dict[str, object],
) -> dict[str, object]:
    index = WORKER_PLAN.index(agent_id)
    result = WORKER_CONTRACTS[index].model_validate(payload)
    outputs = state["outputs"]
    if index == 0:
        _verify_required_items(result, len(request.required_practice_items))
        for item in result.fixed_requirements:
            if item.source_type == "required_item":
                source = request.required_practice_items[item.source_item_index].strip()
                if item.source_evidence.strip() != source:
                    raise ValueError("필수 실습 항목의 근거가 입력 원문과 다릅니다.")
    elif index == 1:
        requirements = ProjectRequirementResult.model_validate(outputs[WORKER_PLAN[0]])
        _verify_mapping(requirements, result, request)
    else:
        requirements = ProjectRequirementResult.model_validate(outputs[WORKER_PLAN[0]])
        mapping = ProjectMappingResult.model_validate(outputs[WORKER_PLAN[1]])
        _verify_guide(requirements, mapping, result)
    return result.model_dump()


def _failed(
    reason: str,
    error: str,
    state: dict[str, object],
    trace: list[dict[str, object]],
    results: list[dict[str, object]],
    status: str = "failed",
) -> dict[str, object]:
    return {
        "status": status,
        "reason": reason,
        "ready_for_implementation": False,
        "guide": None,
        "results": results,
        "state": state,
        "trace": trace,
        "error": error,
    }


async def run_practice_supervisor(
    request: PracticeGuideRequest,
    tracker: RunTracker | None = None,
    max_llm_calls: int = MAX_LLM_CALLS,
) -> dict[str, object]:
    """03의 engine.supervisor_loop처럼 다음 Worker를 반복 선택·검증한다."""
    state: dict[str, object] = {"completed_agents": [], "outputs": {}}
    trace: list[dict[str, object]] = []
    results: list[dict[str, object]] = []
    llm_calls = 0
    if tracker:
        tracker.advance("orchestrator", "input_contract_verified", "강사 자료와 프로젝트 구조 입력을 확인했습니다.")

    while llm_calls < max_llm_calls:
        expected = _expected_next(state)
        supervisor_context = {
            "completed_agents": state["completed_agents"],
            "verified_outputs": state["outputs"],
            "allowed_sequence": [*WORKER_PLAN, "finish 또는 request_human_decision"],
            "currently_allowed_next": expected,
        }
        decision = await run_agent(
            get_agent("supervisor_agent"),
            request.student_question,
            context=supervisor_context,
            tracker=tracker,
        )
        llm_calls += 1
        trace.append({
            "step": len(trace) + 1,
            "actor": "supervisor_agent",
            "action": "select",
            "status": decision["status"],
            "expected_next": expected,
            "selected_next": (decision.get("result") or {}).get("next_agent"),
            "reason": (decision.get("result") or {}).get("reason"),
            "error": decision.get("error"),
        })
        if decision.get("result") is None:
            return _failed("supervisor_failed", str(decision.get("error") or "Supervisor 결과가 없습니다."), state, trace, results)
        try:
            selected = PracticeSupervisorDecision.model_validate(decision["result"]).next_agent
        except ValidationError as error:
            return _failed("supervisor_contract_failed", str(error), state, trace, results)
        if selected != expected:
            return _failed(
                "invalid_transition",
                f"허용된 다음 행동은 {expected}이지만 Supervisor가 {selected}을(를) 선택했습니다.",
                state, trace, results, status="blocked",
            )
        if selected in {"finish", "request_human_decision"}:
            guide = PracticeGuideResult.model_validate(state["outputs"][WORKER_PLAN[-1]])
            if tracker:
                tracker.advance(
                    "supervisor_agent",
                    "implementation_ready" if selected == "finish" else "decision_required",
                    "제작을 시작할 수 있습니다." if selected == "finish" else "가이드 초안을 작성했으며 사람의 결정이 필요합니다.",
                )
            return {
                "status": "completed" if selected == "finish" else "needs_decision",
                "reason": selected,
                "ready_for_implementation": guide.ready_for_implementation,
                "guide": guide.model_dump(),
                "results": results,
                "state": state,
                "trace": trace,
                "error": None,
            }
        if selected in state["completed_agents"]:
            return _failed("duplicate_worker", f"이미 실행한 Worker입니다: {selected}", state, trace, results, status="blocked")
        if llm_calls >= max_llm_calls:
            break

        worker = await run_agent(
            get_agent(selected),
            request.student_question,
            context=_worker_context(request, state, selected),
            tracker=tracker,
        )
        llm_calls += 1
        trace.append({
            "step": len(trace) + 1,
            "actor": selected,
            "action": "execute",
            "status": worker["status"],
            "tools": worker.get("tools", []),
            "error": worker.get("error"),
        })
        if worker.get("result") is None:
            return _failed("worker_failed", str(worker.get("error") or "Worker 결과가 없습니다."), state, trace, results)
        try:
            verified = _verify_worker(selected, worker["result"], request, state)
        except (ValidationError, ValueError) as error:
            if tracker:
                tracker.event("contract_guard", "contract_rejected", "failed", str(error), agent_id=selected)
            return _failed("contract_failed", str(error), state, trace, results)
        state["completed_agents"].append(selected)
        state["outputs"][selected] = verified
        results.append({"agent_id": selected, "result": verified, "tool_results": worker.get("tool_results", {})})
        trace.append({"step": len(trace) + 1, "actor": "contract_guard", "action": "verified", "status": "completed", "agent_id": selected})
        if tracker:
            tracker.advance("contract_guard", "worker_verified", f"{selected} 출력 계약과 이전 결과를 검증했습니다.")

    return _failed("max_llm_calls", f"LLM 호출 상한 {max_llm_calls}회에 도달했습니다.", state, trace, results)


async def execute_practice_supervisor_tracked(run_id: str, request: PracticeGuideRequest) -> None:
    """Background 실행 결과를 기존 Redis Snapshot에 기록한다."""
    tracker = RunTracker(run_id, total_steps=22)
    tracker.start("Supervisor가 수업 프로젝트 가이드 실행을 준비하고 있습니다.")
    try:
        result = await run_practice_supervisor(request, tracker=tracker)
        result["run_id"] = run_id
        if result["status"] in {"completed", "needs_decision"}:
            tracker.finish(result)
        else:
            tracker.fail(result["error"] or result["reason"], result)
    except Exception as error:
        tracker.fail(f"{type(error).__name__}: {error}")
