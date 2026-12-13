from types import SimpleNamespace
from unittest.mock import Mock
import pytest

from tdoc.config import InputError, TDocError
from tdoc.llm import FakeLLM, OpenAILLM
from tdoc.schema import LLMProvider

SENTINEL = "sk-sentinel-secret-key-do-not-leak-9999"


def test_fake_llm_fixed_response_and_counter():
    llm: LLMProvider = FakeLLM("비밀번호는 12자 이상입니다 [1].")
    assert llm.call_count == 0
    out1 = llm.generate("질문 1", "시스템 메시지")
    out2 = llm.generate("질문 2")
    assert out1 == "비밀번호는 12자 이상입니다 [1]."
    assert out2 == "비밀번호는 12자 이상입니다 [1]."
    assert llm.call_count == 2
    assert len(llm.calls) == 2
    assert llm.calls[0] == ("질문 1", "시스템 메시지")
    assert llm.calls[0].prompt == "질문 1"
    assert llm.calls[0].system_message == "시스템 메시지"
    assert llm.calls[1] == ("질문 2", "")


def test_fake_llm_sequence_and_callable():
    seq_llm = FakeLLM(responses=["첫째 [1]", "둘째 [2]"])
    assert seq_llm.generate("p1") == "첫째 [1]"
    assert seq_llm.generate("p2") == "둘째 [2]"
    assert seq_llm.call_count == 2

    fn_llm = FakeLLM(lambda prompt, sys_msg: f"{sys_msg}:{prompt} [1]")
    assert fn_llm.generate("질문", "규칙") == "규칙:질문 [1]"
    assert fn_llm.call_count == 1


def test_openai_llm_lazy_key_reading(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    # Instantiation must not read OPENAI_API_KEY or fail when key is absent.
    llm = OpenAILLM()
    assert llm.model == "gpt-4.1-mini"
    assert llm.temperature == 0
    assert llm.call_count == 0

    with pytest.raises(InputError):
        llm.generate("비밀번호 규정 알려줘", "시스템")


def test_openai_llm_calls_gpt_4_1_mini_with_temperature_zero():
    mock_client = Mock()
    mock_client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="  비밀번호는 12자 이상입니다 [1].  "))]
    )
    llm = OpenAILLM(client=mock_client)
    answer = llm.generate("질문: 비밀번호", "시스템 프롬프트")

    assert answer == "비밀번호는 12자 이상입니다 [1]."
    assert llm.call_count == 1
    mock_client.chat.completions.create.assert_called_once_with(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": "시스템 프롬프트"},
            {"role": "user", "content": "질문: 비밀번호"},
        ],
        temperature=0,
    )


def test_openai_llm_sentinel_key_never_leaks(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", SENTINEL)
    mock_client = Mock()
    mock_client.chat.completions.create.side_effect = RuntimeError(f"Auth failed for key {SENTINEL}")
    llm = OpenAILLM(client=mock_client)

    assert SENTINEL not in repr(llm)
    with pytest.raises(TDocError) as exc:
        llm.generate("질문", "시스템")
    assert SENTINEL not in str(exc.value)
