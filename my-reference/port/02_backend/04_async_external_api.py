"""비동기 HTTP Client를 재사용하고 Timeout과 상태 오류를 구분한다."""

import httpx
from fastapi import FastAPI, HTTPException

app = FastAPI()


async def fetch_weather(city: str, client: httpx.AsyncClient) -> dict:
    try:
        response = await client.get("https://example.com/weather", params={"city": city})
        response.raise_for_status()
        return response.json()
    except httpx.TimeoutException as error:
        raise HTTPException(status_code=504, detail="weather API timeout") from error
    except httpx.HTTPStatusError as error:
        raise HTTPException(status_code=502, detail="weather API error") from error


@app.get("/weather/{city}")
async def weather(city: str) -> dict:
    async with httpx.AsyncClient(timeout=5) as client:
        return await fetch_weather(city, client)

