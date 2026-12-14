import asyncio

from contracts import TravelRequest
from orchestrator import orchestrate
from importlib import import_module

handoff_module = import_module("11_handoff")
guardrails = import_module("14_guardrails")


def test_orchestrator_combines_agent_results() -> None:
    result = asyncio.run(orchestrate(TravelRequest(destination="제주", days=2, budget=500_000)))
    assert result.weather.agent == "weather"
    assert result.hotel.agent == "hotel"
    assert len(result.schedule) == 2


def test_handoff_changes_owner() -> None:
    handoff = handoff_module.Handoff("task-1", "supervisor", "hotel", "숙소 조회", ("제주",), "supervisor")
    accepted = handoff_module.accept(handoff, "hotel")
    assert accepted.owner == "hotel"
    assert accepted.status == "accepted"


def test_context_is_limited_by_role() -> None:
    context = {"destination": "제주", "budget": 500000, "secret": "hidden"}
    assert guardrails.scoped_context("hotel", context) == {"destination": "제주", "budget": 500000}
