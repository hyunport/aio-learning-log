"""상태 코드와 응답 계약을 외부 서비스 없이 검증한다."""

from fastapi.testclient import TestClient

from app.main import create_app
from app.services.memo import memo_service


client = TestClient(create_app())


def setup_function() -> None:
    memo_service.clear()


def test_create_and_read_memo() -> None:
    created = client.post("/memos", json={"title": "학습", "content": "FastAPI"})
    assert created.status_code == 201
    memo_id = created.json()["id"]

    response = client.get(f"/memos/{memo_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "학습"


def test_list_update_and_delete_memo() -> None:
    created = client.post("/memos", json={"title": "수정 전", "content": "내용"}).json()

    listed = client.get("/memos")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    updated = client.patch(f"/memos/{created['id']}", json={"title": "수정 후"})
    assert updated.status_code == 200
    assert updated.json() == {"id": created["id"], "title": "수정 후", "content": "내용"}

    deleted = client.delete(f"/memos/{created['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/memos/{created['id']}").status_code == 404


def test_missing_memo() -> None:
    response = client.get("/memos/999")
    assert response.status_code == 404


def test_update_and_delete_missing_memo() -> None:
    assert client.patch("/memos/999", json={"title": "없음"}).status_code == 404
    assert client.delete("/memos/999").status_code == 404


def test_validation_error() -> None:
    response = client.post("/memos", json={"title": "", "content": "내용"})
    assert response.status_code == 422

