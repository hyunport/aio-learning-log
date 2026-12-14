"""Cosine Similarity로 질문 Vector와 가까운 문서 Vector를 찾는다."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class VectorDocument:
    text: str
    embedding: list[float]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or not left:
        raise ValueError("두 Vector의 차원이 같아야 합니다.")
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    magnitude = math.sqrt(sum(a * a for a in left)) * math.sqrt(sum(b * b for b in right))
    return dot / magnitude if magnitude else 0.0


def search(query_vector: list[float], documents: list[VectorDocument], limit: int = 3) -> list[VectorDocument]:
    ranked = sorted(documents, key=lambda item: cosine_similarity(query_vector, item.embedding), reverse=True)
    return ranked[:limit]

