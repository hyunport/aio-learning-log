"""모델의 JSON 텍스트를 Pydantic으로 검증한다."""

import json

from pydantic import BaseModel, Field

from providers import create_provider


class TravelPlan(BaseModel):
    destination: str
    days: int = Field(ge=1, le=30)
    activities: list[str]


provider = create_provider()
raw = provider.generate([
    {"role": "system", "content": "설명 없이 JSON만 반환하세요. 키는 destination, days, activities입니다."},
    {"role": "user", "content": "제주 2박 3일 계획을 만들어줘."},
])
plan = TravelPlan.model_validate(json.loads(raw))
print(plan.model_dump())

