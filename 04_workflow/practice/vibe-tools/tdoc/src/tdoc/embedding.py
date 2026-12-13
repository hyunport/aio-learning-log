"""Local deterministic embeddings and a lazy OpenAI boundary."""
from collections import Counter
import hashlib
import math
import os
import re
import unicodedata
from .config import InputError, TDocError


def validate_vector(vector, dimensions=None) -> list[float]:
    try:
        values = list(vector)
        if not values or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in values):
            raise ValueError
        result = [float(x) for x in values]
        if any(not math.isfinite(x) for x in result) or (dimensions is not None and len(result) != dimensions):
            raise ValueError
        return result
    except (ValueError, TypeError, OverflowError):
        raise TDocError("Invalid embedding vector or dimension mismatch") from None


class FakeEmbedding:
    provider_name = "fake"
    model = "sha256-word-frequency-v1"

    def __init__(self, dimensions: int = 512):
        if isinstance(dimensions, bool) or not isinstance(dimensions, int) or dimensions <= 0:
            raise InputError("Embedding dimensions must be a positive integer")
        self.dimensions = dimensions
        self.document_calls = 0
        self.query_calls = 0
        self.embedded_chunks = 0
        self.document_inputs: list[str] = []

    @property
    def embedding_calls(self):
        return self.document_calls

    def _vector(self, text):
        tokens = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold())
        vector = [0.0] * self.dimensions
        for word, count in Counter(tokens).items():
            slot = int.from_bytes(hashlib.sha256(word.encode()).digest(), "big") % self.dimensions
            vector[slot] += count
        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        self.document_calls += 1
        self.embedded_chunks += len(texts)
        self.document_inputs.extend(texts)
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        self.query_calls += 1
        return self._vector(text)


class OpenAIEmbedding:
    provider_name = "openai"
    model = "text-embedding-3-large"

    def __init__(self, *, dimensions: int = 3072, batch_size: int = 128):
        if any(isinstance(x, bool) or not isinstance(x, int) or x <= 0 for x in (dimensions, batch_size)):
            raise InputError("Dimensions and batch size must be positive integers")
        self.dimensions = dimensions
        self.batch_size = batch_size
        self.document_calls = 0
        self.query_calls = 0
        self.embedded_chunks = 0
        self._client = None

    @property
    def embedding_calls(self):
        return self.document_calls

    def _get_client(self):
        if self._client is None:
            key = os.environ.get("OPENAI_API_KEY")
            if not key or not key.strip():
                raise InputError("OPENAI_API_KEY is required")
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=key, max_retries=0, timeout=30.0)
            except Exception:
                raise TDocError("Unable to initialize embedding provider") from None
        return self._client

    def _request(self, texts, *, query=False):
        client = self._get_client()
        if query:
            self.query_calls += 1
        else:
            self.document_calls += 1
            self.embedded_chunks += len(texts)
        try:
            response = client.embeddings.create(input=texts, model=self.model,
                                                dimensions=self.dimensions, encoding_format="float")
            rows = sorted(response.data, key=lambda row: row.index)
            if [row.index for row in rows] != list(range(len(texts))):
                raise ValueError
            return [validate_vector(row.embedding, self.dimensions) for row in rows]
        except Exception:
            raise TDocError("Embedding request failed or returned invalid vectors") from None

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for start in range(0, len(texts), self.batch_size):
            vectors.extend(self._request(texts[start:start + self.batch_size]))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._request([text], query=True)[0]
