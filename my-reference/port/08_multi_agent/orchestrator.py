"""독립 작업은 병렬 실행하고 결과는 Supervisor가 하나로 조립한다."""

import asyncio

from contracts import AgentResult, TravelPlan, TravelRequest


async def weather_agent(request: TravelRequest) -> AgentResult:
    await asyncio.sleep(0)
    return AgentResult(agent="weather", summary="맑음", data={"temperature": 23})


async def hotel_agent(request: TravelRequest) -> AgentResult:
    await asyncio.sleep(0)
    return AgentResult(agent="hotel", summary="예산 내 호텔 2곳", data={"count": 2})


async def orchestrate(request: TravelRequest) -> TravelPlan:
    weather, hotel = await asyncio.gather(weather_agent(request), hotel_agent(request))
    schedule = [f"1일차: {request.destination} 도착", "2일차: 추천 장소 방문"]
    return TravelPlan(destination=request.destination, weather=weather, hotel=hotel, schedule=schedule[: request.days])


if __name__ == "__main__":
    result = asyncio.run(orchestrate(TravelRequest(destination="제주", days=2, budget=500_000)))
    print(result.model_dump_json(indent=2))

