"""Memo API가 주고받는 데이터 형태를 정의한다."""

from pydantic import BaseModel, Field


class MemoCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    content: str = Field(default="", max_length=2_000)


class MemoUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    content: str | None = Field(default=None, max_length=2_000)


class Memo(MemoCreate):
    id: int
