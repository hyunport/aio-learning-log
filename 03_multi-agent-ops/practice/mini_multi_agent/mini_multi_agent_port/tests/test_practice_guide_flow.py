import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.orchestration.practice_guide_flow import execute_practice_guide_tracked, run_practice_guide  # noqa: E402
from app.schemas.contracts import PracticeGuideRequest  # noqa: E402


def agent_result(agent_id: str, result: dict | None) -> dict:
    return {
        "status": "completed" if result else "failed",
        "agent_id": agent_id,
        "result": result,
        "error": None if result else "test failure",
    }


def request(decided: bool = True) -> PracticeGuideRequest:
    return PracticeGuideRequest(
        oral_project_description="Agent와 계약을 만들고 Router에 실행 URL을 추가합니다.",
        required_practice_items=["Agent 작성", "Output 계약 작성"],
        project_structure=[
            "backend/app/agents/registry.py",
            "backend/app/schemas/contracts.py",
        ],
        student_question="어떤 순서로 진행해야 하나요?",
        decided_ideas={"scenario": "수업 프로젝트 가이드"} if decided else {},
    )


def requirement_payload() -> dict:
    return {
        "agent_id": "project_requirement_agent",
        "project_goal": "검증된 실습 가이드 작성",
        "fixed_requirements": [
            {
                "requirement_id": "REQ-1",
                "description": "Agent 작성",
                "source_type": "required_item",
                "source_item_index": 0,
                "source_evidence": "Agent 작성",
            },
            {
                "requirement_id": "REQ-2",
                "description": "Output 계약 작성",
                "source_type": "required_item",
                "source_item_index": 1,
                "source_evidence": "Output 계약 작성",
            },
        ],
        "human_decisions": [
            {
                "decision_id": "scenario",
                "title": "시나리오",
                "description": "해결할 문제를 선택합니다.",
                "required": True,
            }
        ],
        "deliverables": ["Agent", "Output 계약"],
        "test_requirements": [],
        "ambiguous_points": [],
    }


def mapping_payload(ready: bool = True) -> dict:
    return {
        "agent_id": "project_mapping_agent",
        "decided_items": (
            [{"decision_id": "scenario", "value": "수업 프로젝트 가이드"}]
            if ready else []
        ),
        "undecided_items": [] if ready else ["scenario"],
        "mappings": [
            {
                "requirement_id": "REQ-1",
                "target_files": ["backend/app/agents/registry.py"],
                "action": "modify",
                "reason": "Agent 등록",
            },
            {
                "requirement_id": "REQ-2",
                "target_files": ["backend/app/schemas/contracts.py"],
                "action": "modify",
                "reason": "계약 등록",
            },
        ],
        "existing_files": [
            "backend/app/agents/registry.py",
            "backend/app/schemas/contracts.py",
        ],
        "new_files": [],
        "reference_files": [],
        "unmapped_requirements": [],
        "ready_for_implementation": ready,
    }


def guide_payload(ready: bool = True) -> dict:
    return {
        "agent_id": "practice_guide_agent",
        "title": "실습 가이드",
        "overview": "Agent와 계약을 작성합니다.",
        "steps": [
            {
                "order": 1,
                "title": "Agent 작성",
                "description": "Agent를 등록합니다.",
                "requirement_ids": ["REQ-1"],
                "target_files": ["backend/app/agents/registry.py"],
                "completion_condition": "Agent가 조회됩니다.",
            },
            {
                "order": 2,
                "title": "계약 작성",
                "description": "Output 계약을 등록합니다.",
                "requirement_ids": ["REQ-2"],
                "target_files": ["backend/app/schemas/contracts.py"],
                "completion_condition": "계약 Schema가 조회됩니다.",
            },
        ],
        "swagger_tests": ["GET /api/contracts"],
        "completion_checklist": ["Agent 등록", "계약 등록"],
        "cautions": [],
        "unresolved_questions": [] if ready else ["시나리오를 정해 주세요."],
        "ready_for_implementation": ready,
        "next_action": "제작 시작" if ready else "시나리오 결정",
    }


class PracticeGuideFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_verified_results_are_passed_through_all_agents(self) -> None:
        mocked = AsyncMock(side_effect=[
            agent_result("project_requirement_agent", requirement_payload()),
            agent_result("project_mapping_agent", mapping_payload()),
            agent_result("practice_guide_agent", guide_payload()),
        ])
        with patch("app.orchestration.practice_guide_flow.run_agent", mocked):
            result = await run_practice_guide(request())

        self.assertEqual(result["status"], "completed")
        self.assertTrue(result["ready_for_implementation"])
        self.assertEqual(mocked.await_count, 3)
        self.assertEqual(mocked.await_args_list[1].kwargs["context"]["requirements"]["project_goal"], "검증된 실습 가이드 작성")

    async def test_undecided_human_item_returns_needs_decision(self) -> None:
        mocked = AsyncMock(side_effect=[
            agent_result("project_requirement_agent", requirement_payload()),
            agent_result("project_mapping_agent", mapping_payload(ready=False)),
            agent_result("practice_guide_agent", guide_payload(ready=False)),
        ])
        with patch("app.orchestration.practice_guide_flow.run_agent", mocked):
            result = await run_practice_guide(request(decided=False))

        self.assertEqual(result["status"], "needs_decision")
        self.assertFalse(result["ready_for_implementation"])

    async def test_missing_required_item_skips_following_agents(self) -> None:
        payload = requirement_payload()
        payload["fixed_requirements"].pop()
        mocked = AsyncMock(return_value=agent_result("project_requirement_agent", payload))
        with patch("app.orchestration.practice_guide_flow.run_agent", mocked):
            result = await run_practice_guide(request())

        self.assertEqual(result["status"], "failed")
        self.assertEqual(mocked.await_count, 1)
        self.assertEqual(result["trace"][-1], {"actor": "practice_guide_agent", "action": "skipped"})

    async def test_needs_decision_finishes_background_run(self) -> None:
        result = {
            "status": "needs_decision",
            "ready_for_implementation": False,
            "guide": {"unresolved_questions": ["시나리오를 정해 주세요."]},
        }
        tracker = MagicMock()
        with (
            patch("app.orchestration.practice_guide_flow.RunTracker", return_value=tracker),
            patch("app.orchestration.practice_guide_flow.run_practice_guide", AsyncMock(return_value=result)),
        ):
            await execute_practice_guide_tracked("run-test", request(decided=False))

        tracker.finish.assert_called_once()
        tracker.fail.assert_not_called()
        self.assertEqual(result["run_id"], "run-test")


if __name__ == "__main__":
    unittest.main()
