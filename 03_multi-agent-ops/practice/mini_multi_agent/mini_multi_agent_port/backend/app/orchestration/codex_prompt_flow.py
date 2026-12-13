"""두 강사 자료로 로컬 Codex용 프롬프트 하나를 만드는 Supervisor 흐름."""

from pydantic import ValidationError

from app.agents.registry import get_agent
from app.agents.runtime import run_agent
from app.observability.tracker import RunTracker
from app.schemas.codex_prompt import (
    CodexPromptDraft,
    CodexPromptRequest,
    CodexPromptReview,
    CodexPromptSupervisorDecision,
    ProjectBriefResult,
)


SUPERVISOR_ID = "codex_prompt_supervisor_agent"
BRIEF_ID = "project_brief_agent"
WRITER_ID = "codex_prompt_writer_agent"
REVIEWER_ID = "codex_prompt_reviewer_agent"
MAX_LLM_CALLS = 15  # 기본 7회 + 작성·검토 재시도 최대 2회
MAX_WRITER_ATTEMPTS = 3
MAX_REVIEW_FORMAT_FAILURES = 3


def _required_lines(request: CodexPromptRequest) -> list[str]:
    return [line.strip() for line in request.required_items_text.splitlines() if line.strip()]


def _verify_brief(payload: dict, request: CodexPromptRequest) -> ProjectBriefResult:
    brief = ProjectBriefResult.model_validate(payload)
    lines = _required_lines(request)
    required = [item for item in brief.requirements if item.source_type == "required_item"]
    indexes = [item.source_item_index for item in required]
    if len(indexes) != len(set(indexes)) or set(indexes) != set(range(len(lines))):
        raise ValueError("강사님의 필수 실습 항목이 누락되거나 중복됐습니다.")
    for item in required:
        if item.source_evidence.strip() != lines[item.source_item_index]:
            raise ValueError("필수 실습 항목의 근거가 입력 원문과 다릅니다.")
    for item in brief.requirements:
        if item.source_type == "oral_description" and item.source_evidence.strip() not in request.oral_description:
            raise ValueError("구두 설명 요구사항의 근거가 입력 원문에 없습니다.")
    return brief


def _verify_draft(payload: dict, brief: ProjectBriefResult) -> CodexPromptDraft:
    draft = CodexPromptDraft.model_validate(payload)
    required_ids = {item.requirement_id for item in brief.requirements}
    covered = draft.covered_requirement_ids
    if len(covered) != len(set(covered)) or set(covered) != required_ids:
        raise ValueError("프롬프트 초안의 요구사항 반영 목록이 분석 결과와 다릅니다.")
    return draft


def _verify_review(payload: dict, brief: ProjectBriefResult) -> CodexPromptReview:
    review = CodexPromptReview.model_validate(payload)
    requirement_ids = {item.requirement_id for item in brief.requirements}
    if not set(review.missing_requirement_ids) <= requirement_ids:
        raise ValueError("검토 결과에 존재하지 않는 요구사항 ID가 포함됐습니다.")
    return review


def _next_allowed(state: dict[str, object]) -> str:
    if state["brief"] is None:
        return BRIEF_ID
    if state["draft"] is None or (state["review"] is not None and not state["review"]["approved"]):
        return WRITER_ID
    if state["review"] is None:
        return REVIEWER_ID
    return "finish"


def _failed(reason: str, error: str, state: dict, trace: list[dict]) -> dict[str, object]:
    return {
        "status": "failed",
        "reason": reason,
        "prompt_text": None,
        "review": state["review"],
        "attempts": state["attempts"],
        "trace": trace,
        "error": error,
    }


async def run_codex_prompt(
    request: CodexPromptRequest,
    tracker: RunTracker | None = None,
    max_llm_calls: int = MAX_LLM_CALLS,
) -> dict[str, object]:
    """Worker 결과마다 Supervisor가 다음 실행을 고르고 거절된 초안을 고친다."""
    state: dict[str, object] = {
        "brief": None,
        "draft": None,
        "review": None,
        "review_format_failures": 0,
        "attempts": {BRIEF_ID: 0, WRITER_ID: 0, REVIEWER_ID: 0},
    }
    trace: list[dict[str, object]] = []
    llm_calls = 0
    if tracker:
        tracker.advance("orchestrator", "input_verified", "구두 설명과 필수 실습 항목 두 자료를 받았습니다.")

    while llm_calls < max_llm_calls:
        next_allowed = _next_allowed(state)
        if next_allowed == WRITER_ID and state["attempts"][WRITER_ID] >= MAX_WRITER_ATTEMPTS:
            return _failed("max_revisions", "검토 피드백을 반영해 두 번 다시 작성했지만 승인되지 않았습니다.", state, trace)

        supervisor = await run_agent(
            get_agent(SUPERVISOR_ID),
            "검증된 자료와 검토 결과를 보고 다음 실행 대상을 선택하세요.",
            context={
                "brief": state["brief"],
                "draft": state["draft"],
                "review": state["review"],
                "attempts": state["attempts"],
                "currently_allowed_next": next_allowed,
                "max_writer_attempts": MAX_WRITER_ATTEMPTS,
            },
            tracker=tracker,
        )
        llm_calls += 1
        selected = (supervisor.get("result") or {}).get("next_agent")
        trace.append({
            "step": len(trace) + 1,
            "actor": SUPERVISOR_ID,
            "action": "select",
            "status": supervisor["status"],
            "selected_next": selected,
            "reason": (supervisor.get("result") or {}).get("reason"),
            "error": supervisor.get("error"),
        })
        if supervisor.get("result") is None:
            return _failed("supervisor_failed", str(supervisor.get("error") or "Supervisor 결과가 없습니다."), state, trace)
        try:
            decision = CodexPromptSupervisorDecision.model_validate(supervisor["result"])
        except ValidationError as error:
            return _failed("supervisor_contract_failed", str(error), state, trace)
        if decision.next_agent != next_allowed:
            return _failed("invalid_transition", f"현재 허용된 행동은 {next_allowed}입니다.", state, trace)
        if selected == "finish":
            draft = CodexPromptDraft.model_validate(state["draft"])
            review = CodexPromptReview.model_validate(state["review"])
            if not review.approved:
                return _failed("review_not_approved", "검토가 승인되지 않았습니다.", state, trace)
            if tracker:
                tracker.advance("orchestrator", "prompt_approved", "최종 로컬 Codex 프롬프트를 승인했습니다.")
            return {
                "status": "completed",
                "reason": "review_approved",
                "prompt_text": draft.prompt_text,
                "review": review.model_dump(),
                "attempts": state["attempts"],
                "trace": trace,
                "error": None,
            }
        if llm_calls >= max_llm_calls:
            break

        if selected == BRIEF_ID:
            context = {
                "oral_description": request.oral_description,
                "required_items_text": request.required_items_text,
                "required_lines": _required_lines(request),
            }
        elif selected == WRITER_ID:
            context = {
                "verified_brief": state["brief"],
                "required_items_text": request.required_items_text,
                "previous_draft": state["draft"],
                "review_feedback": state["review"]["feedback"] if state["review"] else [],
            }
        else:
            context = {"verified_brief": state["brief"], "draft": state["draft"]}

        worker_message = "로컬 Codex용 개발 프롬프트를 준비하세요."
        if selected == REVIEWER_ID and state["review_format_failures"]:
            worker_message += (
                " 이전 검토 응답이 출력 계약에 맞지 않았습니다. "
                "approved=true이면 feedback과 missing_requirement_ids를 모두 빈 배열로, "
                "approved=false이면 구체적인 feedback을 한 개 이상 작성하세요."
            )
        worker = await run_agent(get_agent(selected), worker_message, context=context, tracker=tracker)
        llm_calls += 1
        state["attempts"][selected] += 1
        trace.append({
            "step": len(trace) + 1,
            "actor": selected,
            "action": "execute",
            "status": worker["status"],
            "attempt": state["attempts"][selected],
            "tools": worker.get("tools", []),
            "error": worker.get("error"),
        })
        if worker.get("result") is None:
            if selected == REVIEWER_ID and worker.get("error_code") == "invalid_structured_response":
                state["review_format_failures"] += 1
                if state["review_format_failures"] < MAX_REVIEW_FORMAT_FAILURES:
                    if tracker:
                        tracker.event(REVIEWER_ID, "review_format_retry", "started", "검토 응답의 출력 계약이 맞지 않아 다시 검토합니다.", attempt=state["review_format_failures"])
                    continue
            return _failed("worker_failed", str(worker.get("error") or "Worker 결과가 없습니다."), state, trace)
        try:
            if selected == BRIEF_ID:
                verified = _verify_brief(worker["result"], request)
                state["brief"] = verified.model_dump()
            elif selected == WRITER_ID:
                verified = _verify_draft(worker["result"], ProjectBriefResult.model_validate(state["brief"]))
                state["draft"] = verified.model_dump()
                state["review"] = None
            else:
                verified = _verify_review(worker["result"], ProjectBriefResult.model_validate(state["brief"]))
                state["review"] = verified.model_dump()
                state["review_format_failures"] = 0
                trace[-1]["approved"] = verified.approved
                trace[-1]["feedback"] = verified.feedback
        except (ValidationError, ValueError) as error:
            if tracker:
                tracker.event("contract_guard", "contract_rejected", "failed", str(error), agent_id=selected)
            return _failed("contract_failed", str(error), state, trace)
        trace.append({
            "step": len(trace) + 1,
            "actor": "contract_guard",
            "action": "verified",
            "status": "completed",
            "agent_id": selected,
        })
        if tracker:
            tracker.advance("contract_guard", "worker_verified", f"{selected} 출력 계약을 확인했습니다.")

    return _failed("max_llm_calls", f"LLM 호출 상한 {max_llm_calls}회에 도달했습니다.", state, trace)


async def execute_codex_prompt_tracked(run_id: str, request: CodexPromptRequest) -> None:
    tracker = RunTracker(run_id, total_steps=34)
    tracker.start("로컬 Codex용 프롬프트 생성을 준비하고 있습니다.")
    try:
        result = await run_codex_prompt(request, tracker=tracker)
        result["run_id"] = run_id
        if result["status"] == "completed":
            tracker.finish(result)
        else:
            tracker.fail(result["error"] or result["reason"], result)
    except Exception as error:
        tracker.fail(f"{type(error).__name__}: {error}")
