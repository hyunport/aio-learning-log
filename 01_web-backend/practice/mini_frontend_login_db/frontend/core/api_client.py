"""모든 메뉴 API에서 공통으로 사용하는 HTTP 요청 기능."""

import os
from typing import Any

import httpx


# BACKEND_URL = "http://127.0.0.1:8000"
BACKEND_URL = "https://mini-frontend-login-db.onrender.com"
# Render 무료 인스턴스가 잠들어 있다가 깨어날 때 15초보다 오래 걸릴 수 있다.
REQUEST_TIMEOUT = 60.0


# 로컬에서는 http://127.0.0.1:8000, Streamlit에서는 Render 주소
"""
BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000",
).rstrip("/")
"""

class BackendAPIError(Exception):
    """백엔드 연결 또는 API 응답 처리 중 발생한 오류입니다."""


def request(method: str, path: str, json: dict[str, Any] | None = None):
    try:
        response = httpx.request(
            method,
            f"{BACKEND_URL}{path}",
            json=json,
            timeout=REQUEST_TIMEOUT,
        )
    except httpx.TimeoutException as error:
        raise BackendAPIError("백엔드 응답 시간이 초과되었습니다.") from error
    except httpx.RequestError as error:
        raise BackendAPIError(
            "백엔드 서버에 연결할 수 없습니다. 서버 실행 상태를 확인해 주세요."
        ) from error

    try:
        payload = response.json()
    except ValueError as error:
        raise BackendAPIError(
            "백엔드가 올바른 JSON을 반환하지 않았습니다."
        ) from error

    if response.status_code >= 400:
        message = payload.get("detail", "백엔드 요청에 실패했습니다.")
        raise BackendAPIError(message)

    return payload