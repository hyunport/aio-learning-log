"""강사 자료와 프로젝트 구조를 검증해 단계별 실습 가이드를 만든다."""

from pydantic import ValidationError

from app.agents.registry import get_agent
from app.agents.runtime import run_agent
from app.observability.tracker import RunTracker
from app.schemas.contracts import (
    PracticeGuideRequest,
    PracticeGuideResult,
    ProjectMappingResult,
    ProjectRequirementResult,
)


AGENT_IDS = (
    "project_requirement_agent",
    "project_mapping_agent",
    "practice_guide_agent",
)


def _verify_required_items(result: ProjectRequirementResult, item_count: int) -> None:
    indexes = [
        item.source_item_index
        for item in result.fixed_requirements
        if item.source_type == "required_item"
    ]
    expected = set(range(item_count))
    if len(indexes) != len(set(indexes)) or set(indexes) != expected:
        missing = sorted(expected - set(indexes))
        raise ValueError(f"강사님의 필수 실습 항목이 누락되거나 중복됐습니다: {missing}")


def _verify_mapping(
    requirements: ProjectRequirementResult,
    mapping: ProjectMappingResult,
    request: PracticeGuideRequest,
) -> None:
    requirement_ids = {item.requirement_id for item in requirements.fixed_requirements}
    decision_ids = {item.decision_id for item in requirements.human_decisions}
    required_decision_ids = {
        item.decision_id for item in requirements.human_decisions if item.required
    }
    decided_ids = {item.decision_id for item in mapping.decided_items}
    undecided_ids = set(mapping.undecided_items)
    mapped_ids = {item.requirement_id for item in mapping.mappings}
    unmapped_ids = set(mapping.unmapped_requirements)
    structure_paths = set(request.project_structure)

    if not decided_ids <= decision_ids or not undecided_ids <= decision_ids:
        raise ValueError("정의되지 않은 사람의 결정 항목이 포함됐습니다.")
    if decided_ids & undecided_ids:
        raise ValueError("같은 결정 항목을 결정됨과 미결정으로 동시에 표시할 수 없습니다.")
    if not required_decision_ids <= decided_ids | undecided_ids:
        raise ValueError("필수 결정 항목의 상태가 누락됐습니다.")
    if not mapped_ids <= requirement_ids or not unmapped_ids <= requirement_ids:
        raise ValueError("정의되지 않은 요구사항을 파일에 연결했습니다.")
    if mapped_ids & unmapped_ids or mapped_ids | unmapped_ids != requirement_ids:
        raise ValueError("모든 요구사항은 매핑 또는 미매핑 중 하나로 분류돼야 합니다.")

    for item in mapping.decided_items:
        if item.decision_id not in request.decided_ideas:
            raise ValueError(f"사용자가 결정하지 않은 값을 확정했습니다: {item.decision_id}")
        if item.value != str(request.decided_ideas[item.decision_id]):
            raise ValueError(f"사용자가 결정한 값과 다릅니다: {item.decision_id}")

    for path in mapping.existing_files + mapping.reference_files:
        if path not in structure_paths:
            raise ValueError(f"프로젝트 구조에 없는 기존 경로입니다: {path}")
    for item in mapping.mappings:
        if item.action in {"modify", "reference"}:
            unknown = sorted(set(item.target_files) - structure_paths)
            if unknown:
                raise ValueError(f"프로젝트 구조에 없는 기존 경로입니다: {unknown}")
        if item.action == "create" and any(path in structure_paths for path in item.target_files):
            raise ValueError("이미 존재하는 경로를 새 파일로 분류했습니다.")


def _verify_guide(
    requirements: ProjectRequirementResult,
    mapping: ProjectMappingResult,
    guide: PracticeGuideResult,
) -> None:
    requirement_ids = {item.requirement_id for item in requirements.fixed_requirements}
    mapped_paths = {path for item in mapping.mappings for path in item.target_files}
    covered_ids = set()

    for step in guide.steps:
        unknown_ids = set(step.requirement_ids) - requirement_ids
        unknown_paths = set(step.target_files) - mapped_paths
        if unknown_ids:
            raise ValueError(f"가이드에 정의되지 않은 요구사항이 있습니다: {sorted(unknown_ids)}")
        if unknown_paths:
            raise ValueError(f"가이드에 검증되지 않은 파일이 있습니다: {sorted(unknown_paths)}")
        covered_ids.update(step.requirement_ids)

    if mapping.ready_for_implementation and covered_ids != requirement_ids:
        missing = sorted(requirement_ids - covered_ids)
        raise ValueError(f"가이드에서 필수 요구사항이 누락됐습니다: {missing}")
    if guide.ready_for_implementation != mapping.ready_for_implementation:
        raise ValueError("파일 매핑과 최종 가이드의 제작 가능 상태가 다릅니다.")


def _failed_response(
    stage: int,
    results: list[dict[str, object]],
    trace: list[dict[str, str]],
    error: Exception | str,
    tracker: RunTracker | None = None,
) -> dict[str, object]:
    failed_agent = AGENT_IDS[stage]
    trace.append({"actor": failed_agent, "action": "failed"})
    if tracker:
        tracker.event(failed_agent, "contract_rejected", "failed", str(error))
    for agent_id in AGENT_IDS[stage + 1:]:
        trace.append({"actor": agent_id, "action": "skipped"})
        if tracker:
            tracker.event(agent_id, "skipped", "skipped", "선행 Agent 실행 또는 계약 검증에 실패했습니다.")
    return {
        "status": "failed",
        "ready_for_implementation": False,
        "guide": None,
        "results": results,
        "trace": trace,
        "error": str(error),
    }


async def run_practice_guide(
    request: PracticeGuideRequest,
    tracker: RunTracker | None = None,
) -> dict[str, object]:
    """세 Agent를 순차 실행하고 검증된 결과만 다음 단계로 전달한다."""

    trace: list[dict[str, str]] = []
    results: list[dict[str, object]] = []
    source_context = {
        "required_practice_items": request.required_practice_items,
        "oral_project_description": request.oral_project_description,
    }
    if tracker:
        tracker.advance(
            "orchestrator",
            "input_contract_verified",
            "프로젝트 설명, 필수 실습 항목과 프로젝트 구조 입력을 확인했습니다.",
        )

    trace.append({"actor": AGENT_IDS[0], "action": "started"})
    requirement_agent = await run_agent(
        get_agent(AGENT_IDS[0]), request.student_question, context=source_context, tracker=tracker
    )
    payload = requirement_agent.get("result")
    if payload is None:
        return _failed_response(0, results, trace, requirement_agent.get("error") or "요구사항 분석 결과가 없습니다.", tracker)
    try:
        requirements = ProjectRequirementResult.model_validate(payload)
        _verify_required_items(requirements, len(request.required_practice_items))
    except (ValidationError, ValueError) as error:
        return _failed_response(0, results, trace, error, tracker)
    if tracker:
        tracker.advance(
            "contract_guard",
            "requirements_verified",
            "강사님의 필수 실습 항목과 ProjectRequirementResult를 교차 검증했습니다.",
        )
    trace.append({"actor": AGENT_IDS[0], "action": "completed"})
    results.append({"agent_id": AGENT_IDS[0], "result": requirements.model_dump()})

    mapping_context = {
        "requirements": requirements.model_dump(),
        "project_structure": request.project_structure,
        "decided_ideas": request.decided_ideas,
    }
    trace.append({"actor": AGENT_IDS[1], "action": "started"})
    mapping_agent = await run_agent(
        get_agent(AGENT_IDS[1]), request.student_question, context=mapping_context, tracker=tracker
    )
    payload = mapping_agent.get("result")
    if payload is None:
        return _failed_response(1, results, trace, mapping_agent.get("error") or "프로젝트 매핑 결과가 없습니다.", tracker)
    try:
        mapping = ProjectMappingResult.model_validate(payload)
        _verify_mapping(requirements, mapping, request)
    except (ValidationError, ValueError) as error:
        return _failed_response(1, results, trace, error, tracker)
    if tracker:
        tracker.advance(
            "contract_guard",
            "mapping_verified",
            "요구사항, 사람의 결정 상태와 프로젝트 경로를 교차 검증했습니다.",
        )
    trace.append({"actor": AGENT_IDS[1], "action": "completed"})
    results.append({"agent_id": AGENT_IDS[1], "result": mapping.model_dump()})

    guide_context = {
        "requirements": requirements.model_dump(),
        "project_mapping": mapping.model_dump(),
        "student_question": request.student_question,
    }
    trace.append({"actor": AGENT_IDS[2], "action": "started"})
    guide_agent = await run_agent(
        get_agent(AGENT_IDS[2]), request.student_question, context=guide_context, tracker=tracker
    )
    payload = guide_agent.get("result")
    if payload is None:
        return _failed_response(2, results, trace, guide_agent.get("error") or "실습 가이드 결과가 없습니다.", tracker)
    try:
        guide = PracticeGuideResult.model_validate(payload)
        _verify_guide(requirements, mapping, guide)
    except (ValidationError, ValueError) as error:
        return _failed_response(2, results, trace, error, tracker)
    if tracker:
        tracker.advance(
            "contract_guard",
            "guide_verified",
            "모든 필수 요구사항이 단계별 가이드에 반영됐는지 검증했습니다.",
        )
    trace.append({"actor": AGENT_IDS[2], "action": "completed"})
    results.append({"agent_id": AGENT_IDS[2], "result": guide.model_dump()})

    if tracker:
        tracker.advance(
            "orchestrator",
            "implementation_ready" if guide.ready_for_implementation else "decision_required",
            "제작을 시작할 수 있습니다." if guide.ready_for_implementation else "사람이 추가로 결정할 항목이 남아 있습니다.",
        )

    return {
        "status": "completed" if guide.ready_for_implementation else "needs_decision",
        "ready_for_implementation": guide.ready_for_implementation,
        "guide": guide.model_dump(),
        "results": results,
        "trace": trace,
        "error": None,
    }


async def execute_practice_guide_tracked(
    run_id: str,
    request: PracticeGuideRequest,
) -> None:
    """Background에서 가이드를 실행하고 Redis Snapshot에 최종 상태를 저장한다."""

    tracker = RunTracker(run_id, total_steps=11)
    tracker.start("수업 프로젝트 실습 가이드 생성을 준비하고 있습니다.")
    try:
        result = await run_practice_guide(request, tracker=tracker)
        result["run_id"] = run_id
        if result["status"] in {"completed", "needs_decision"}:
            tracker.finish(result)
        else:
            tracker.fail("실습 가이드 Agent 실행 또는 계약 검증에 실패했습니다.", result)
    except Exception as error:
        tracker.fail(f"{type(error).__name__}: {error}")
