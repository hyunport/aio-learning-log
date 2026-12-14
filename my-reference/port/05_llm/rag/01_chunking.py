"""문맥 손실을 줄이기 위해 일부가 겹치는 문자 단위 Chunk를 만든다."""


def chunk_text(text: str, size: int = 500, overlap: int = 80) -> list[str]:
    if size < 1 or overlap < 0 or overlap >= size:
        raise ValueError("0 <= overlap < size 조건이 필요합니다.")
    normalized = " ".join(text.split())
    step = size - overlap
    return [normalized[start : start + size] for start in range(0, len(normalized), step) if normalized[start : start + size]]


if __name__ == "__main__":
    print(chunk_text("가" * 1200))

