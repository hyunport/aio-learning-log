"""환경변수를 코드의 설정 객체로 변환한다."""

import os
from dataclasses import dataclass

from dotenv import find_dotenv, load_dotenv


@dataclass(frozen=True)
class LLMConfig:
    provider: str
    model: str
    api_key: str | None = None
    base_url: str | None = None


def load_config() -> LLMConfig:
    load_dotenv(find_dotenv(usecwd=True))
    provider = os.getenv("LLM_PROVIDER", "ollama").lower()
    if provider == "openai":
        return LLMConfig(provider, os.getenv("OPENAI_MODEL", "gpt-4.1-mini"), os.getenv("OPENAI_API_KEY"))
    if provider == "gemini":
        return LLMConfig(provider, os.getenv("GEMINI_MODEL", "gemini-2.0-flash"), os.getenv("GEMINI_API_KEY"))
    if provider == "ollama":
        return LLMConfig(provider, os.getenv("OLLAMA_MODEL", "llama3.2"), base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    raise ValueError(f"지원하지 않는 LLM_PROVIDER: {provider}")
