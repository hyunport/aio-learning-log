"""모든 API의 성공 응답 모양을 통일하기 위한 공통 모델입니다."""

from typing import Any

from pydantic import BaseModel


class ApiResponse(BaseModel):
    """프론트엔드에 전달할 공통 응답 구조를 정의합니다.

    Pydantic의 ``BaseModel``을 상속하면 FastAPI가 이 객체를 JSON으로
    자동 변환하고, 필드 타입도 검사해 줍니다.
    """

    # 요청 처리가 성공했으면 True, 실패했으면 False를 사용합니다.
    success: bool
    # 사용자 화면 등에 표시할 수 있는 간단한 처리 결과입니다.
    message: str
    # 실제 결과 데이터입니다. 객체, 목록 등 여러 타입을 받을 수 있어 Any를 사용합니다.
    # 결과가 없는 응답도 만들 수 있도록 기본값을 None으로 지정합니다.
    data: Any | None = None
