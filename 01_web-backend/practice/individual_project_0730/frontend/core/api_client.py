"""프론트엔드에서 공통으로 사용하는 백엔드 HTTP 요청 기능입니다."""

import os
from typing import Any

import httpx


BACKEND_URL = os.getenv(
    "MINI_BACKEND_URL",
    "https://individual-project-0730.onrender.com",
).rstrip("/")
REQUEST_TIMEOUT = 15.0


class BackendAPIError(Exception):
    """백엔드 연결 또는 API 응답 처리 중 발생한 오류입니다."""


def _error_message(payload: Any) -> str:
    if isinstance(payload, dict):
        detail = payload.get("detail")
        if isinstance(detail, str):
            return detail
        if isinstance(detail, list):
            messages = [
                item.get("msg", "입력값을 확인해 주세요.")
                for item in detail
                if isinstance(item, dict)
            ]
            if messages:
                return " ".join(messages)

    return "요청 처리 중 오류가 발생했습니다."


def request(
    method: str,
    path: str,
    json: dict[str, Any] | None = None,
) -> dict[str, Any] | list[dict[str, Any]]:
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
        raise BackendAPIError("백엔드가 올바른 JSON을 반환하지 않았습니다.") from error

    if not response.is_success:
        raise BackendAPIError(_error_message(payload))

    if not isinstance(payload, (dict, list)):
        raise BackendAPIError("백엔드 응답 형식이 올바르지 않습니다.")

    return payload
