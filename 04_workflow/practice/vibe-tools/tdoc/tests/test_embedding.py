from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from tdoc.config import InputError, TDocError
from tdoc.embedding import FakeEmbedding, OpenAIEmbedding, validate_vector


def test_fake_word_frequency_and_counters():
    fake = FakeEmbedding()
    a, b = fake.embed_documents(["Apple apple 배", "apple 배"])
    assert a == fake.embed_query("ＡＰＰＬＥ apple 배")
    assert sum(a) == 3 and sum(b) == 2
    assert fake.document_calls == 1 and fake.query_calls == 1
    assert fake.embedded_chunks == 2
    assert fake.embed_documents([]) == []
    assert fake.document_calls == 1
    assert a == FakeEmbedding().embed_query("apple apple 배")


def test_openai_lazy_without_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    provider = OpenAIEmbedding()
    assert provider._client is None
    assert provider.embed_documents([]) == []
    with pytest.raises(InputError, match="OPENAI_API_KEY"):
        provider.embed_query("q")


def test_openai_batches_model_dimensions_and_response_order():
    provider = OpenAIEmbedding(dimensions=2, batch_size=2)
    client = Mock()
    def response(**kwargs):
        return SimpleNamespace(data=[SimpleNamespace(index=i, embedding=[float(i), 1.]) for i in reversed(range(len(kwargs["input"])))])
    client.embeddings.create.side_effect = response
    provider._client = client
    assert provider.embed_documents(["a", "b", "c"]) == [[0., 1.], [1., 1.], [0., 1.]]
    assert provider.document_calls == 2 and provider.embedded_chunks == 3
    provider.embed_query("q")
    assert provider.query_calls == 1 and provider.document_calls == 2
    assert client.embeddings.create.call_args.kwargs == {"input": ["q"], "model": "text-embedding-3-large", "dimensions": 2, "encoding_format": "float"}


def test_client_key_is_read_at_first_request(monkeypatch):
    import openai
    provider = OpenAIEmbedding(dimensions=2)
    client = Mock()
    client.embeddings.create.return_value = SimpleNamespace(data=[SimpleNamespace(index=0, embedding=[1., 0.])])
    constructor = Mock(return_value=client)
    monkeypatch.setattr(openai, "OpenAI", constructor)
    monkeypatch.setenv("OPENAI_API_KEY", "sentinel-only-test-key")
    provider.embed_query("q")
    assert constructor.call_args.kwargs["api_key"] == "sentinel-only-test-key"
    assert constructor.call_args.kwargs["max_retries"] == 0


@pytest.mark.parametrize("vector", [[], [float("nan")], [float("inf")], [True], ["1"], None])
def test_invalid_vectors(vector):
    with pytest.raises(TDocError): validate_vector(vector)


def test_openai_rejects_bad_count_and_dimensions():
    provider = OpenAIEmbedding(dimensions=2)
    provider._client = Mock()
    for rows in ([], [SimpleNamespace(index=0, embedding=[1.])], [SimpleNamespace(index=1, embedding=[1.,0.])]):
        provider._client.embeddings.create.return_value = SimpleNamespace(data=rows)
        with pytest.raises(TDocError): provider.embed_query("q")
