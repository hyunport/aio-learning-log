"""사용자가 동의했고 민감하지 않은 기억만 개인화 문맥에 포함한다."""

SENSITIVE_KINDS = {"password", "token", "payment", "health"}


def safe_preferences(memories: list[dict]) -> list[str]:
    return [
        memory["content"]
        for memory in memories
        if memory.get("consented") is True and memory.get("kind") not in SENSITIVE_KINDS
    ]


def personalization_context(memories: list[dict]) -> str:
    values = safe_preferences(memories)
    return "사용자가 저장에 동의한 선호:\n- " + "\n- ".join(values) if values else "저장된 선호 없음"

