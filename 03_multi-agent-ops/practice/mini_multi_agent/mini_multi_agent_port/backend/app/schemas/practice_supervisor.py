"""수업 프로젝트 가이드 Supervisor의 선택 계약."""

from typing import Literal

from pydantic import BaseModel, Field


class PracticeSupervisorDecision(BaseModel):
    agent_id: Literal["supervisor_agent"] = "supervisor_agent"
    next_agent: Literal[
        "project_requirement_agent",
        "project_mapping_agent",
        "practice_guide_agent",
        "request_human_decision",
        "finish",
    ]
    reason: str = Field(min_length=1)
