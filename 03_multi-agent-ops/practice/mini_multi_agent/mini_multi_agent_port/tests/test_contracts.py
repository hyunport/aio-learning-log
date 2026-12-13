import sys
import unittest
from pathlib import Path

from pydantic import ValidationError


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.schemas.contracts import (  # noqa: E402
    BudgetAgentInput,
    BudgetResult,
    PracticeGuideResult,
    ProjectMappingResult,
    SupportCaseResult,
    ValidationRequest,
)
from app.services.contract_service import validate_contract  # noqa: E402


class ContractTests(unittest.TestCase):
    def test_support_case_requires_order_id_when_completed(self) -> None:
        with self.assertRaises(ValidationError):
            SupportCaseResult.model_validate({
                "issue": "배송 지연",
                "requested_action": "확인 방법 안내",
                "completed": True,
                "missing_information": [],
            })

    def test_incomplete_support_case_lists_missing_information(self) -> None:
        result = SupportCaseResult.model_validate({
            "order_id": None,
            "issue": "배송 지연",
            "requested_action": "확인 방법 안내",
            "completed": False,
            "missing_information": ["order_id"],
        })
        self.assertFalse(result.completed)

    def test_budget_agent_input_is_valid(self) -> None:
        request = BudgetAgentInput.model_validate({
            "destination": "부산",
            "days": 3,
            "total_budget": 600_000,
        })
        self.assertEqual(request.days, 3)

    def test_zero_days_are_rejected_before_agent_execution(self) -> None:
        with self.assertRaises(ValidationError):
            BudgetAgentInput.model_validate({
                "destination": "부산",
                "days": 0,
                "total_budget": 600_000,
            })

    def test_budget_total_must_equal_breakdown(self) -> None:
        with self.assertRaises(ValidationError):
            BudgetResult.model_validate({
                "breakdown": {"transport": 60_000, "lodging": 220_000, "food": 150_000, "reserve": 170_000},
                "total": 550_000,
            })

    def test_place_result_can_be_validated_through_api_contract(self) -> None:
        request = ValidationRequest(contract_name="PlaceResult", payload={
            "agent_id": "place_agent",
            "places": ["감천문화마을"],
            "selection_reason": "대중교통으로 접근할 수 있습니다.",
        })
        self.assertTrue(validate_contract(request)["valid"])

    def test_wrong_agent_role_is_rejected(self) -> None:
        request = ValidationRequest(contract_name="WeatherResult", payload={
            "agent_id": "budget_agent",
            "forecast_summary": "맑음",
            "source_confirmed": True,
        })
        self.assertFalse(validate_contract(request)["valid"])

    def test_mapping_cannot_be_ready_with_undecided_items(self) -> None:
        with self.assertRaises(ValidationError):
            ProjectMappingResult.model_validate({
                "mappings": [{
                    "requirement_id": "REQ-1",
                    "target_files": ["backend/app/agents/new_agent.py"],
                    "action": "create",
                    "reason": "새 Agent 파일",
                }],
                "undecided_items": ["scenario"],
                "ready_for_implementation": True,
            })

    def test_guide_steps_must_be_sequential(self) -> None:
        with self.assertRaises(ValidationError):
            PracticeGuideResult.model_validate({
                "title": "가이드",
                "overview": "실습 순서",
                "steps": [{
                    "order": 2,
                    "title": "Agent 작성",
                    "description": "Agent를 작성합니다.",
                    "requirement_ids": ["REQ-1"],
                    "target_files": ["backend/app/agents/new_agent.py"],
                    "completion_condition": "Agent 등록 완료",
                }],
                "swagger_tests": ["GET /api/agents"],
                "completion_checklist": ["Agent 확인"],
                "ready_for_implementation": True,
                "next_action": "제작 시작",
            })


if __name__ == "__main__":
    unittest.main()
