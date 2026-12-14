"""검색한 문서 조각만 근거로 답하도록 모델 문맥을 구성한다."""

import re

from providers import create_provider

DOCUMENTS = [
    "수하물은 국내선 기준 출발 30분 전까지 위탁해야 합니다.",
    "호텔 체크인은 오후 3시이며 체크아웃은 오전 11시입니다.",
    "예약 취소는 체크인 2일 전까지 무료입니다.",
]


def retrieve(question: str, limit: int = 2) -> list[str]:
    words = set(re.findall(r"[가-힣A-Za-z0-9]+", question.lower()))
    scored = [(len(words & set(re.findall(r"[가-힣A-Za-z0-9]+", doc.lower()))), doc) for doc in DOCUMENTS]
    return [doc for score, doc in sorted(scored, reverse=True)[:limit] if score > 0]


question = input("질문> ")
context = retrieve(question)
if not context:
    print("관련 문서를 찾지 못했습니다.")
else:
    prompt = f"문서:\n{'\n'.join(context)}\n\n질문: {question}\n문서에 있는 내용만 사용해 답하세요."
    print(create_provider().generate([{"role": "user", "content": prompt}]))

