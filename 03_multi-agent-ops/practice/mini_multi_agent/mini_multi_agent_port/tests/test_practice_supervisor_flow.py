import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.agents.loader import load_practice_guide_agents  # noqa: E402
from app.agents.registry import get_agent  # noqa: E402
from app.agents.runtime import tool_arguments  # noqa: E402
from app.main import app  # noqa: E402
from app.orchestration.practice_supervisor_flow import (  # noqa: E402
    execute_practice_supervisor_tracked,
    run_practice_supervisor,
)
from app.schemas.contracts import PracticeGuideRequest  # noqa: E402
from mcp_server.tools.practice_guide_tools import get_practice_project_reference  # noqa: E402


def request(decided: bool = True) -> PracticeGuideRequest:
    return PracticeGuideRequest(
        oral_project_description="강사님이 Agent 선언과 Swagger 검증을 안내한 구두 설명입니다.",
        required_practice_items=["Agent를 YAML로 선언"],
        project_structure=["backend/app/agents/registry.py"],
        student_question="이번 실습을 어떤 순서로 진행하나요?",
        decided_ideas={"scenario": "수업 프로젝트 가이드"} if decided else {},
    )


def requirements() -> dict:
    return {
        "agent_id": "project_requirement_agent",
        "project_goal": "실습 가이드 작성",
        "fixed_requirements": [{
            "requirement_id": "REQ-1",
            "description": "Agent를 YAML로 선언",
            "source_type": "required_item",
            "source_item_index": 0,
            "source_evidence": "Agent를 YAML로 선언",
        }],
        "human_decisions": [{
            "decision_id": "scenario",
            "title": "시나리오",
            "description": "팀이 주제를 선택합니다.",
            "required": True,
        }],
        "deliverables": ["Agent YAML"],
        "test_requirements": ["Swagger 테스트"],
    }


def mapping(ready: bool = True) -> dict:
    return {
        "agent_id": "project_mapping_agent",
        "decided_items": [{"decision_id": "scenario", "value": "수업 프로젝트 가이드"}] if ready else [],
        "undecided_items": [] if ready else ["scenario"],
        "mappings": [{
            "requirement_id": "REQ-1",
            "target_files": ["backend/app/agents/registry.py"],
            "action": "modify",
            "reason": "Agent 등록을 확인합니다.",
        }],
        "existing_files": ["backend/app/agents/registry.py"],
        "new_files": [],
        "reference_files": [],
        "unmapped_requirements": [],
        "ready_for_implementation": ready,
    }


def guide(ready: bool = True) -> dict:
    return {
        "agent_id": "practice_guide_agent",
        "title": "실습 가이드 초안",
        "overview": "Agent 등록을 확인합니다.",
        "steps": [{
            "order": 1,
            "title": "Agent 등록",
            "description": "YAML 선언을 Registry에 등록합니다.",
            "requirement_ids": ["REQ-1"],
            "target_files": ["backend/app/agents/registry.py"],
            "completion_condition": "Agent 목록에 표시됩니다.",
        }],
        "swagger_tests": ["GET /api/agents"],
        "completion_checklist": ["Agent 등록 확인"],
        "unresolved_questions": [] if ready else ["시나리오를 결정해 주세요."],
        "ready_for_implementation": ready,
        "next_action": "구현 시작" if ready else "시나리오 결정",
    }


def output(agent_id: str, payload: dict) -> dict:
    return {
        "status": "completed",
        "agent_id": agent_id,
        "result": payload,
        "tools": ["get_practice_project_reference"] if agent_id == "project_mapping_agent" else [],
        "tool_results": {"get_practice_project_reference": get_practice_project_reference()}
        if agent_id == "project_mapping_agent" else {},
        "error": None,
    }


def decision(next_agent: str) -> dict:
    return output("supervisor_agent", {
        "agent_id": "supervisor_agent",
        "next_agent": next_agent,
        "reason": "검증된 State의 다음 단계입니다.",
    })


class PracticeSupervisorTests(unittest.IsolatedAsyncioTestCase):
    async def test_supervisor_completes_verified_worker_plan(self) -> None:
        mocked = AsyncMock(side_effect=[
            decision("project_requirement_agent"), output("project_requirement_agent", requirements()),
            decision("project_mapping_agent"), output("project_mapping_agent", mapping()),
            decision("practice_guide_agent"), output("practice_guide_agent", guide()),
            decision("finish"),
        ])
        with patch("app.orchestration.practice_supervisor_flow.run_agent", mocked):
            result = await run_practice_supervisor(request())

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["state"]["completed_agents"], [
            "project_requirement_agent", "project_mapping_agent", "practice_guide_agent",
        ])
        self.assertEqual(mocked.await_count, 7)
        self.assertEqual(result["results"][1]["tool_results"]["get_practice_project_reference"]["source"], "mock")

    async def test_undecided_idea_keeps_draft_and_requests_human_decision(self) -> None:
        mocked = AsyncMock(side_effect=[
            decision("project_requirement_agent"), output("project_requirement_agent", requirements()),
            decision("project_mapping_agent"), output("project_mapping_agent", mapping(False)),
            decision("practice_guide_agent"), output("practice_guide_agent", guide(False)),
            decision("request_human_decision"),
        ])
        with patch("app.orchestration.practice_supervisor_flow.run_agent", mocked):
            result = await run_practice_supervisor(request(decided=False))

        self.assertEqual(result["status"], "needs_decision")
        self.assertFalse(result["ready_for_implementation"])
        self.assertEqual(result["guide"]["unresolved_questions"], ["시나리오를 결정해 주세요."])

    async def test_supervisor_cannot_skip_required_worker(self) -> None:
        mocked = AsyncMock(return_value=decision("practice_guide_agent"))
        with patch("app.orchestration.practice_supervisor_flow.run_agent", mocked):
            result = await run_practice_supervisor(request())

        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "invalid_transition")
        self.assertEqual(mocked.await_count, 1)

    async def test_wrong_source_evidence_stops_before_mapping(self) -> None:
        invalid = requirements()
        invalid["fixed_requirements"][0]["source_evidence"] = "다른 문장"
        mocked = AsyncMock(side_effect=[
            decision("project_requirement_agent"), output("project_requirement_agent", invalid),
        ])
        with patch("app.orchestration.practice_supervisor_flow.run_agent", mocked):
            result = await run_practice_supervisor(request())

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "contract_failed")
        self.assertEqual(mocked.await_count, 2)

    async def test_background_needs_decision_is_not_marked_failed(self) -> None:
        result = {"status": "needs_decision", "reason": "request_human_decision", "error": None}
        tracker = MagicMock()
        with (
            patch("app.orchestration.practice_supervisor_flow.RunTracker", return_value=tracker),
            patch("app.orchestration.practice_supervisor_flow.run_practice_supervisor", AsyncMock(return_value=result)),
        ):
            await execute_practice_supervisor_tracked("run-test", request(decided=False))
        tracker.finish.assert_called_once()
        tracker.fail.assert_not_called()


class PracticeGuideMockTests(unittest.TestCase):
    def test_yaml_workers_and_mock_tool_are_connected(self) -> None:
        agents = load_practice_guide_agents()
        self.assertEqual(set(agents), {
            "project_requirement_agent", "project_mapping_agent", "practice_guide_agent",
        })
        self.assertTrue(all(agent.provider == "openai" for agent in agents.values()))
        self.assertEqual(get_agent("supervisor_agent").provider, "openai")
        self.assertEqual(
            agents["project_mapping_agent"].allowed_tools,
            frozenset({"get_practice_project_reference"}),
        )
        self.assertEqual(tool_arguments("get_practice_project_reference", "어떤 프로젝트인가요?"), {})
        reference = get_practice_project_reference()
        self.assertEqual(reference["source"], "mock")
        self.assertTrue(reference["reference_only"])

    def test_swagger_endpoint_executes_supervisor_flow(self) -> None:
        mocked = AsyncMock(side_effect=[
            decision("project_requirement_agent"), output("project_requirement_agent", requirements()),
            decision("project_mapping_agent"), output("project_mapping_agent", mapping()),
            decision("practice_guide_agent"), output("practice_guide_agent", guide()),
            decision("finish"),
        ])
        with patch("app.orchestration.practice_supervisor_flow.run_agent", mocked), TestClient(app) as client:
            response = client.post("/api/runs/practice-guide-supervisor", json=request().model_dump())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "completed")
        self.assertEqual(mocked.await_count, 7)

    def test_async_endpoint_dispatches_supervisor_flow(self) -> None:
        worker = AsyncMock()
        with (
            patch("app.routers.workflow.RunTracker"),
            patch("app.routers.workflow.execute_practice_supervisor_tracked", worker),
            TestClient(app) as client,
        ):
            response = client.post("/api/async-runs/practice-guide-supervisor", json=request().model_dump())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "queued")
        self.assertTrue(response.json()["run_id"].startswith("run-"))
        worker.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
