"""상품 라우터의 생성·조회·수정·삭제 응답을 확인하는 테스트입니다."""

from datetime import datetime

from fastapi.testclient import TestClient

from app.main import app
from app.routers import product_router
from app.schemas.product_schema import ProductPublic


# 실제 웹 서버 대신 FastAPI 앱에 테스트 요청을 보내는 클라이언트입니다.
client = TestClient(app)


def make_product(product_id: str = "product-1") -> ProductPublic:
    """여러 테스트에서 반복해서 사용할 가짜 상품을 만듭니다."""

    # 인자가 없으면 기본 ID를 사용하고, 필요하면 테스트에서 다른 ID를 전달합니다.
    return ProductPublic(
        id=product_id,
        name="바지",
        price=10000,
        created_at=datetime.fromisoformat("2026-07-22T10:30:00+09:00"),
    )


def test_create_product_returns_created_product(monkeypatch):
    """상품 생성 성공 시 생성된 상품이 응답에 포함되는지 확인합니다."""

    # 실제 Supabase 접근을 막고 항상 가짜 상품을 반환하게 바꿉니다.
    monkeypatch.setattr(product_router, "product_create", lambda product: make_product())

    # 사용자가 보내는 것과 같은 JSON 본문으로 상품 생성 API를 호출합니다.
    response = client.post(
        "/product/create",
        json={"name": "바지", "price": 10000},
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["data"]["id"] == "product-1"


def test_get_product_returns_404_when_missing(monkeypatch):
    """존재하지 않는 상품을 조회하면 404를 반환하는지 확인합니다."""

    # 서비스가 None을 반환하면 라우터는 상품이 없다고 판단합니다.
    monkeypatch.setattr(product_router, "product_get", lambda product_id: None)

    response = client.get("/product/get/missing-product")

    assert response.status_code == 404
    assert response.json()["detail"] == "상품 ID missing-product를 찾을 수 없습니다."


def test_get_all_products_returns_product_list(monkeypatch):
    """전체 조회 결과에 서비스가 반환한 상품 목록이 담기는지 확인합니다."""

    monkeypatch.setattr(
        product_router,
        "product_get_all",
        lambda: [make_product("product-1"), make_product("product-2")],
    )

    response = client.get("/product/getall")

    assert response.status_code == 200
    assert response.json()["success"] is True
    # 가짜 서비스가 상품 두 개를 반환했으므로 응답 목록의 길이도 2여야 합니다.
    assert len(response.json()["data"]) == 2


def test_update_product_uses_path_product_id(monkeypatch):
    """URL의 상품 ID와 요청 본문이 수정 서비스에 전달되는지 확인합니다."""

    # 서비스가 받은 값을 나중에 검증하기 위한 빈 딕셔너리입니다.
    received = {}

    def fake_update(product_id, product):
        """전달받은 인자를 기록하고 가짜 수정 결과를 반환합니다."""

        received["product_id"] = product_id
        received["name"] = product.name
        received["price"] = product.price
        return make_product(product_id)

    monkeypatch.setattr(product_router, "product_update", fake_update)

    response = client.put(
        "/product/product-1",
        json={"name": "청바지", "price": 20000},
    )

    assert response.status_code == 200
    assert response.json()["data"]["id"] == "product-1"
    # 라우터가 경로와 본문의 값을 빠뜨리지 않고 넘겼는지 한 번에 비교합니다.
    assert received == {
        "product_id": "product-1",
        "name": "청바지",
        "price": 20000,
    }


def test_delete_product_returns_deleted_product(monkeypatch):
    """상품 삭제 성공 시 삭제된 상품 ID가 응답에 포함되는지 확인합니다."""

    # 삭제 서비스도 실제 DB 대신 요청받은 ID의 가짜 상품을 반환하게 합니다.
    monkeypatch.setattr(product_router, "product_delete", lambda product_id: make_product(product_id))

    response = client.delete("/product/delete/product-1")

    assert response.status_code == 200
    assert response.json()["data"]["id"] == "product-1"
