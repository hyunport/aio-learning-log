"""Streamlit과 Backend 사이의 HTTP 세부 처리를 한곳에 모은다."""

import httpx


def ask_backend(message: str, base_url: str = "http://localhost:8000") -> str:
    try:
        response = httpx.post(f"{base_url}/chat", json={"message": message}, timeout=30)
        response.raise_for_status()
        return response.json()["answer"]
    except httpx.TimeoutException as error:
        raise RuntimeError("서버 응답 시간이 초과되었습니다.") from error
    except httpx.HTTPStatusError as error:
        raise RuntimeError(f"서버 오류: {error.response.status_code}") from error

