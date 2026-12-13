from datetime import datetime

from pydantic import BaseModel, Field


class CustomerCreate(BaseModel):
    """고객 등록 요청 데이터입니다."""

    id: str = Field(min_length=1, max_length=50)
    pwd: str = Field(min_length=4, max_length=128)
    name: str = Field(min_length=1, max_length=100)
    age: int = Field(ge=1, le=150)


class CustomerUpdate(BaseModel):
    """고객 수정 요청 데이터입니다. 아이디는 변경하지 않습니다."""

    pwd: str | None = Field(default=None, min_length=4, max_length=128)
    name: str | None = Field(default=None, min_length=1, max_length=100)
    age: int | None = Field(default=None, ge=1, le=150)


class CustomerResponse(BaseModel):
    """비밀번호를 제외한 고객 응답 데이터입니다."""

    id: str
    name: str
    age: int
    created_at: datetime


class HealthResponse(BaseModel):
    status: str
    database: str
