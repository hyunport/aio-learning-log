"""Supabase의 products 테이블에서 상품 CRUD 작업을 수행합니다."""

from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.supabase_client import get_supabase
from app.schemas.product_schema import ProductCreate, ProductPublic, ProductUpdate


def product_create(product: ProductCreate) -> ProductPublic | None:
    """상품 한 개를 저장하고, 생성된 상품을 반환합니다."""

    # 공통 모듈을 통해 Supabase 연결 객체를 얻습니다.
    supabase = get_supabase()

    # 상품 ID와 생성 시각에 사용할 서울의 현재 시간을 구합니다.
    now = datetime.now(ZoneInfo("Asia/Seoul"))

    # table → insert → execute 순서로 쿼리를 만들고 실행합니다.
    result = (
        supabase.table("products")
        .insert(
            {
                # 현재 시각을 마이크로초까지 문자열로 만들어 상품 ID로 사용합니다.
                "id": now.strftime("%Y%m%d%H%M%S%f"),
                "name": product.name,
                "price": product.price,
                # isoformat()은 날짜와 시간대 정보를 ISO 8601 문자열로 만듭니다.
                "created_at": now.isoformat(),
            }
        )
        .execute()
    )

    # Supabase가 결과 행을 돌려주지 않은 경우 생성 실패를 None으로 표현합니다.
    if not result.data:
        return None

    # DB의 딕셔너리를 ProductPublic 객체로 검증한 뒤 반환합니다.
    return ProductPublic.model_validate(result.data[0])


def product_get_all() -> list[ProductPublic]:
    """모든 상품을 조회해 ProductPublic 목록으로 반환합니다."""

    supabase = get_supabase()

    # select("*")는 products 테이블의 모든 컬럼을 조회한다는 뜻입니다.
    result = (
        supabase.table("products")
        .select("*")
        .execute()
    )

    # 리스트 컴프리헨션으로 각 DB 행을 ProductPublic 모델로 변환합니다.
    return [ProductPublic.model_validate(item) for item in result.data]


def product_get(product_id: str) -> ProductPublic | None:
    """ID가 일치하는 상품 한 개를 조회하고 없으면 None을 반환합니다."""

    supabase = get_supabase()

    # eq("id", product_id)는 SQL의 WHERE id = product_id 조건과 같습니다.
    result = (
        supabase.table("products")
        .select("*")
        .eq("id", product_id)
        .execute()
    )
    if not result.data:
        return None
    return ProductPublic.model_validate(result.data[0])


def product_delete(product_id: str) -> ProductPublic | None:
    """ID가 일치하는 상품을 삭제하고 삭제된 데이터를 반환합니다."""

    supabase = get_supabase()
    result = (
        supabase.table("products")
        .delete()
        .eq("id", product_id)
        .execute()
    )
    if not result.data:
        return None
    return ProductPublic.model_validate(result.data[0])


def product_update(
    product_id: str,
    product: ProductUpdate,
) -> ProductPublic | None:
    """상품의 이름과 가격을 수정하고 수정된 데이터를 반환합니다."""

    supabase = get_supabase()

    # update()에는 변경할 값, eq()에는 변경할 행의 조건을 전달합니다.
    result = (
        supabase.table("products")
        .update(
            {
                "name": product.name,
                "price": product.price,
            }
        )
        .eq("id", product_id)
        .execute()
    )
    if not result.data:
        return None
    return ProductPublic.model_validate(result.data[0])
