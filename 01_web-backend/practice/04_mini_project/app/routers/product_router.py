"""상품 CRUD 요청의 URL과 HTTP 응답을 담당하는 라우터입니다."""

from fastapi import APIRouter, HTTPException

from app.core.api_response import ApiResponse
from app.schemas.product_schema import ProductCreate, ProductUpdate
from app.services.product_service import (
    product_create,
    product_delete,
    product_get,
    product_get_all,
    product_update,
)

# 이 객체에 등록한 엔드포인트는 main.py의 include_router()로 앱에 연결됩니다.
product_router = APIRouter(tags=["Product"])

# 자주 사용하는 HTTP 상태 코드의 의미:
# 200 성공, 404 데이터 없음, 422 Pydantic 입력 검증 실패, 500 서버 처리 실패


# 데코레이터는 아래 함수를 POST /product/create 요청과 연결합니다.
@product_router.post("/product/create")
def create(product: ProductCreate) -> ApiResponse:
    """검증된 상품 정보를 서비스에 전달해 새 상품을 생성합니다."""

    created_product = product_create(product)

    # DB가 생성된 데이터를 돌려주지 않으면 서버 처리 실패로 응답합니다.
    if created_product is None:
        raise HTTPException(
            status_code=500,
            detail="상품 등록에 실패했습니다.",
        )
    return ApiResponse(
        success=True,
        message="상품이 등록되었습니다.",
        data=created_product,
    )


# {product_id} 부분은 URL에서 전달되는 경로 매개변수입니다.
@product_router.get("/product/get/{product_id}")
def get(product_id: str) -> ApiResponse:
    """상품 ID로 상품 한 개를 조회합니다."""

    product = product_get(product_id)

    # 조회 결과가 None이면 해당 ID의 상품이 없다는 뜻입니다.
    if product is None:
        raise HTTPException(
            status_code=404,
            detail=f"상품 ID {product_id}를 찾을 수 없습니다."
        )
    return ApiResponse(
        success=True,
        message="상품 조회에 성공했습니다.",
        data=product,
    )


@product_router.get("/product/getall")
def get_all() -> ApiResponse:
    """DB에 저장된 모든 상품을 목록으로 반환합니다."""

    products = product_get_all()
    return ApiResponse(
        success=True,
        message="상품 목록 조회에 성공했습니다.",
        data=products,
    )


@product_router.delete("/product/delete/{product_id}")
def delete(product_id: str) -> ApiResponse:
    """상품 ID에 해당하는 상품을 삭제합니다."""

    # 서비스는 삭제된 상품을 반환하며, 대상이 없으면 None을 반환합니다.
    product = product_delete(product_id)
    if product is None:
        raise HTTPException(
            status_code=404,
            detail=f"상품 ID {product_id}를 찾을 수 없습니다."
        )
    return ApiResponse(
        success=True,
        message="상품이 삭제되었습니다.",
        data=product,
    )


@product_router.put("/product/{product_id}")
def update(product_id: str, product: ProductUpdate) -> ApiResponse:
    """경로의 상품 ID를 요청 본문의 이름과 가격으로 수정합니다."""

    updated_product = product_update(product_id, product)
    if updated_product is None:
        raise HTTPException(
            status_code=404,
            detail=f"상품 ID {product_id}를 찾을 수 없습니다."
        )
    return ApiResponse(
        success=True,
        message="상품이 수정되었습니다.",
        data=updated_product,
    )
