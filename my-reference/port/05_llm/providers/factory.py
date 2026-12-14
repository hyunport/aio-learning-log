"""설정에 맞는 구현체를 선택하되 호출하는 코드는 바꾸지 않는다."""

from .base import LLMProvider
from .config import load_config
from .gemini_provider import GeminiProvider
from .ollama_provider import OllamaProvider
from .openai_provider import OpenAIProvider


def create_provider() -> LLMProvider:
    config = load_config()
    implementations = {
        "openai": OpenAIProvider,
        "gemini": GeminiProvider,
        "ollama": OllamaProvider,
    }
    return implementations[config.provider](config)

