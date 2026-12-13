"""상품 API의 입력값과 출력값 구조를 정의합니다."""

from datetime import datetime

from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    """새 상품을 만들 때 클라이언트가 보내는 값입니다."""

    # 상품명은 1~50글자, 가격은 1 이상의 정수만 허용합니다.
    name: str = Field(min_length=1, max_length=50, examples=["바지"])
    price: int = Field(ge=1, examples=[10000])


class ProductUpdate(BaseModel):
    """기존 상품을 수정할 때 클라이언트가 보내는 값입니다."""

    # 현재 PUT API는 이름과 가격을 모두 받도록 두 필드를 필수로 정의했습니다.
    name: str = Field(min_length=1, max_length=50, examples=["청바지"])
    price: int = Field(ge=1, examples=[20000])


class ProductPublic(BaseModel):
    """DB의 상품 데이터를 외부에 반환할 때 사용하는 공개 모델입니다."""

    # id와 created_at은 서버/DB가 생성하므로 생성·수정 요청 모델에는 없습니다.
    id: str = Field(examples=["20260721170435315246"])
    name: str
    price: int
    created_at: datetime
