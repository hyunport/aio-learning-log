"""모든 Agent가 공유하는 요청과 결과 계약."""

from pydantic import BaseModel, Field


class TravelRequest(BaseModel):
    destination: str
    days: int = Field(ge=1, le=30)
    budget: int = Field(gt=0)


class AgentResult(BaseModel):
    agent: str
    summary: str
    data: dict = Field(default_factory=dict)
    error: str | None = None


class TravelPlan(BaseModel):
    destination: str
    weather: AgentResult
    hotel: AgentResult
    schedule: list[str]
