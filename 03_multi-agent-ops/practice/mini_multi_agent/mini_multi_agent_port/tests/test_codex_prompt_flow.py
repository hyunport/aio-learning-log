"""두 수업 자료에서 단일 로컬 Codex 프롬프트를 만드는 흐름의 단위 테스트."""

import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.agents.loader import load_codex_prompt_agents  # noqa: E402
from app.agents.registry import get_agent  # noqa: E402
from app.main import app  # noqa: E402
from app.orchestration.codex_prompt_flow import run_codex_prompt  # noqa: E402
from app.schemas.codex_prompt import CodexPromptRequest  # noqa: E402


def request() -> CodexPromptRequest:
    return CodexPromptRequest(
        oral_description="이번 실습은 Supervisor가 Worker를 평가하고 필요하면 다시 실행하는 프로젝트입니다.",
        required_items_text="Agent를 YAML에 선언\nSwagger에서 실행하고 Trace 확인",
    )


def brief() -> dict:
    return {
        "agent_id": "project_brief_agent",
        "project_goal": "수업 실습을 위한 로컬 Codex 프롬프트 작성",
        "requirements": [
            {
                "requirement_id": "REQ-1",
                "description": "Agent를 YAML에 선언",
                "source_type": "required_item",
                "source_item_index": 0,
                "source_evidence": "Agent를 YAML에 선언",
            },
            {
                "requirement_id": "REQ-2",
                "description": "Swagger에서 실행하고 Trace 확인",
                "source_type": "required_item",
                "source_item_index": 1,
                "source_evidence": "Swagger에서 실행하고 Trace 확인",
            },
            {
                "requirement_id": "REQ-3",
                "description": "Supervisor가 Worker 결과를 평가하고 재실행",
                "source_type": "oral_description",
                "source_item_index": None,
                "source_evidence": "Supervisor가 Worker를 평가하고 필요하면 다시 실행",
            },
        ],
        "open_questions": [],
    }


def draft(version: int = 1) -> dict:
    return {
        "agent_id": "codex_prompt_writer_agent",
        "prompt_text": (
            f"초안 {version}: 현재 로컬 저장소를 먼저 조사하세요. "
            "Agent를 YAML에 선언하고 Swagger에서 실행해 Trace를 확인해야 합니다. "
            "Supervisor가 Worker 결과를 평가해 부족하면 다시 실행하도록 계획하세요. "
            "작업 계획과 미결정 사항을 제시하고 학생의 승인을 기다리세요. "
            "승인 전에는 파일을 수정하지 말고 승인 후 구현 및 테스트 결과를 보고하세요."
        ),
        "covered_requirement_ids": ["REQ-1", "REQ-2", "REQ-3"],
    }


def review(approved: bool) -> dict:
    return {
        "agent_id": "codex_prompt_reviewer_agent",
        "approved": approved,
        "feedback": [] if approved else ["학생 승인 전 수정 금지 문장을 더 명확히 적으세요."],
        "missing_requirement_ids": [],
    }


def output(agent_id: str, result: dict) -> dict:
    return {
        "status": "completed",
        "agent_id": agent_id,
        "result": result,
        "tools": [],
        "tool_results": {},
        "error": None,
    }


def choice(next_agent: str) -> dict:
    return output("codex_prompt_supervisor_agent", {
        "agent_id": "codex_prompt_supervisor_agent",
        "next_agent": next_agent,
        "reason": "검증된 결과에 맞춰 다음 Worker를 선택합니다.",
    })


def invalid_review() -> dict:
    return {
        "status": "failed",
        "agent_id": "codex_prompt_reviewer_agent",
        "result": None,
        "tools": [],
        "error": "openai 응답이 Agent 출력 계약과 일치하지 않습니다.",
        "error_code": "invalid_structured_response",
        "retryable": True,
    }


def approved_calls() -> list[dict]:
    return [
        choice("project_brief_agent"), output("project_brief_agent", brief()),
        choice("codex_prompt_writer_agent"), output("codex_prompt_writer_agent", draft()),
        choice("codex_prompt_reviewer_agent"), output("codex_prompt_reviewer_agent", review(True)),
        choice("finish"),
    ]


class CodexPromptFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_approved_review_returns_one_copyable_prompt(self) -> None:
        mocked = AsyncMock(side_effect=approved_calls())
        with patch("app.orchestration.codex_prompt_flow.run_agent", mocked):
            result = await run_codex_prompt(request())

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["prompt_text"], draft()["prompt_text"])
        self.assertEqual(result["attempts"]["codex_prompt_writer_agent"], 1)
        self.assertEqual(mocked.await_count, 7)
        self.assertEqual(
            [item["selected_next"] for item in result["trace"] if item["actor"] == "codex_prompt_supervisor_agent"],
            ["project_brief_agent", "codex_prompt_writer_agent", "codex_prompt_reviewer_agent", "finish"],
        )

    async def test_rejected_review_rewrites_with_feedback_then_finishes(self) -> None:
        mocked = AsyncMock(side_effect=[
            choice("project_brief_agent"), output("project_brief_agent", brief()),
            choice("codex_prompt_writer_agent"), output("codex_prompt_writer_agent", draft()),
            choice("codex_prompt_reviewer_agent"), output("codex_prompt_reviewer_agent", review(False)),
            choice("codex_prompt_writer_agent"), output("codex_prompt_writer_agent", draft(2)),
            choice("codex_prompt_reviewer_agent"), output("codex_prompt_reviewer_agent", review(True)),
            choice("finish"),
        ])
        with patch("app.orchestration.codex_prompt_flow.run_agent", mocked):
            result = await run_codex_prompt(request())

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["prompt_text"], draft(2)["prompt_text"])
        self.assertEqual(result["attempts"]["codex_prompt_writer_agent"], 2)
        self.assertEqual(result["attempts"]["codex_prompt_reviewer_agent"], 2)
        self.assertEqual(mocked.await_count, 11)
        writer_context = mocked.await_args_list[7].kwargs["context"]
        self.assertEqual(writer_context["review_feedback"], review(False)["feedback"])

    async def test_invalid_review_format_is_retried_then_approved(self) -> None:
        mocked = AsyncMock(side_effect=[
            choice("project_brief_agent"), output("project_brief_agent", brief()),
            choice("codex_prompt_writer_agent"), output("codex_prompt_writer_agent", draft()),
            choice("codex_prompt_reviewer_agent"), invalid_review(),
            choice("codex_prompt_reviewer_agent"), output("codex_prompt_reviewer_agent", review(True)),
            choice("finish"),
        ])
        with patch("app.orchestration.codex_prompt_flow.run_agent", mocked):
            result = await run_codex_prompt(request())

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["attempts"]["codex_prompt_reviewer_agent"], 2)
        self.assertEqual(mocked.await_count, 9)
        self.assertIn("approved=true", mocked.await_args_list[7].args[1])

    async def test_invalid_review_format_stops_after_three_attempts(self) -> None:
        calls = [
            choice("project_brief_agent"), output("project_brief_agent", brief()),
            choice("codex_prompt_writer_agent"), output("codex_prompt_writer_agent", draft()),
        ]
        for _ in range(3):
            calls.extend([choice("codex_prompt_reviewer_agent"), invalid_review()])
        mocked = AsyncMock(side_effect=calls)
        with patch("app.orchestration.codex_prompt_flow.run_agent", mocked):
            result = await run_codex_prompt(request())

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "worker_failed")
        self.assertEqual(result["attempts"]["codex_prompt_reviewer_agent"], 3)
        self.assertEqual(mocked.await_count, 10)

    async def test_three_rejected_drafts_stop_at_retry_limit(self) -> None:
        calls = [choice("project_brief_agent"), output("project_brief_agent", brief())]
        for version in range(1, 4):
            calls.extend([
                choice("codex_prompt_writer_agent"), output("codex_prompt_writer_agent", draft(version)),
                choice("codex_prompt_reviewer_agent"), output("codex_prompt_reviewer_agent", review(False)),
            ])
        mocked = AsyncMock(side_effect=calls)
        with patch("app.orchestration.codex_prompt_flow.run_agent", mocked):
            result = await run_codex_prompt(request())

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "max_revisions")
        self.assertIsNone(result["prompt_text"])
        self.assertEqual(result["attempts"]["codex_prompt_writer_agent"], 3)
        self.assertEqual(mocked.await_count, 14)

    async def test_supervisor_cannot_skip_requirement_analysis(self) -> None:
        mocked = AsyncMock(return_value=choice("codex_prompt_writer_agent"))
        with patch("app.orchestration.codex_prompt_flow.run_agent", mocked):
            result = await run_codex_prompt(request())

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "invalid_transition")
        self.assertEqual(mocked.await_count, 1)

    async def test_required_line_evidence_must_match_input(self) -> None:
        incorrect = brief()
        incorrect["requirements"][1]["source_evidence"] = "실제 입력과 다른 문장"
        mocked = AsyncMock(side_effect=[
            choice("project_brief_agent"), output("project_brief_agent", incorrect),
        ])
        with patch("app.orchestration.codex_prompt_flow.run_agent", mocked):
            result = await run_codex_prompt(request())

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "contract_failed")
        self.assertEqual(mocked.await_count, 2)


class CodexPromptApiTests(unittest.TestCase):
    def test_openai_workers_are_registered_from_yaml(self) -> None:
        agents = load_codex_prompt_agents()
        self.assertEqual(set(agents), {
            "project_brief_agent", "codex_prompt_writer_agent", "codex_prompt_reviewer_agent",
        })
        self.assertTrue(all(agent.provider == "openai" for agent in agents.values()))
        self.assertEqual(get_agent("codex_prompt_supervisor_agent").provider, "openai")
        self.assertEqual(
            agents["codex_prompt_writer_agent"].allowed_tools,
            frozenset({"get_codex_prompt_checklist"}),
        )

    def test_swagger_route_returns_prompt_without_external_services(self) -> None:
        mocked = AsyncMock(side_effect=approved_calls())
        with patch("app.orchestration.codex_prompt_flow.run_agent", mocked), TestClient(app) as client:
            response = client.post("/api/runs/codex-project-prompt", json=request().model_dump())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "completed")
        self.assertEqual(response.json()["prompt_text"], draft()["prompt_text"])
        self.assertEqual(mocked.await_count, 7)

    def test_route_requires_both_text_inputs(self) -> None:
        with TestClient(app) as client:
            response = client.post("/api/runs/codex-project-prompt", json={"oral_description": "짧음"})
        self.assertEqual(response.status_code, 422)

    def test_async_route_queues_run_without_redis(self) -> None:
        tracked = AsyncMock()
        with (
            patch("app.routers.workflow.RunTracker"),
            patch("app.routers.workflow.execute_codex_prompt_tracked", tracked),
            TestClient(app) as client,
        ):
            response = client.post("/api/async-runs/codex-project-prompt", json=request().model_dump())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "queued")
        self.assertTrue(response.json()["run_id"].startswith("run-"))
        tracked.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
