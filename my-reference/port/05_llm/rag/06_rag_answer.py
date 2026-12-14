"""질문을 Vector 검색하고 검색 문맥만 Provider에 전달한다."""

from importlib import import_module
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from providers import create_provider

embed = import_module("02_embeddings").embed
search_chunks = import_module("04_pgvector_store").search_chunks


def answer(question: str) -> str:
    query_vector = embed([question])[0]
    matches = search_chunks(query_vector)
    context = "\n".join(f"[{index}] {text}" for index, (text, _) in enumerate(matches, start=1))
    prompt = f"문서에 근거해 답하고 문서 번호를 표시하세요. 근거가 없으면 모른다고 답하세요.\n\n{context}\n\n질문: {question}"
    return create_provider().generate([{"role": "user", "content": prompt}])


if __name__ == "__main__":
    print(answer(input("질문> ")))

