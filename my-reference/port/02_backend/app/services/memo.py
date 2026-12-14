"""HTTP와 무관한 메모 저장·조회 로직."""

from ..schemas.memo import Memo, MemoCreate, MemoUpdate


class MemoService:
    def __init__(self) -> None:
        self._items: dict[int, Memo] = {}
        self._next_id = 1

    def create(self, payload: MemoCreate) -> Memo:
        memo = Memo(id=self._next_id, **payload.model_dump())
        self._items[memo.id] = memo
        self._next_id += 1
        return memo

    def get(self, memo_id: int) -> Memo | None:
        return self._items.get(memo_id)

    def list(self) -> list[Memo]:
        return list(self._items.values())

    def update(self, memo_id: int, payload: MemoUpdate) -> Memo | None:
        current = self.get(memo_id)
        if current is None:
            return None
        updated = current.model_copy(update=payload.model_dump(exclude_unset=True))
        self._items[memo_id] = updated
        return updated

    def delete(self, memo_id: int) -> bool:
        return self._items.pop(memo_id, None) is not None

    def clear(self) -> None:
        self._items.clear()
        self._next_id = 1


memo_service = MemoService()
