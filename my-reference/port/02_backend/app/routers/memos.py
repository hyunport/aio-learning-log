"""요청을 검증하고 Service 결과를 응답으로 변환한다."""

from fastapi import APIRouter, HTTPException, Response, status

from ..schemas.memo import Memo, MemoCreate, MemoUpdate
from ..services.memo import memo_service

router = APIRouter(prefix="/memos", tags=["memos"])


@router.post("", response_model=Memo, status_code=201)
def create_memo(payload: MemoCreate) -> Memo:
    return memo_service.create(payload)


@router.get("", response_model=list[Memo])
def list_memos() -> list[Memo]:
    return memo_service.list()


@router.get("/{memo_id}", response_model=Memo)
def read_memo(memo_id: int) -> Memo:
    memo = memo_service.get(memo_id)
    if memo is None:
        raise HTTPException(status_code=404, detail="memo not found")
    return memo


@router.patch("/{memo_id}", response_model=Memo)
def update_memo(memo_id: int, payload: MemoUpdate) -> Memo:
    memo = memo_service.update(memo_id, payload)
    if memo is None:
        raise HTTPException(status_code=404, detail="memo not found")
    return memo


@router.delete("/{memo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memo(memo_id: int) -> Response:
    if not memo_service.delete(memo_id):
        raise HTTPException(status_code=404, detail="memo not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
