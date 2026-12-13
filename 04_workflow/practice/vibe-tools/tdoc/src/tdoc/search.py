"""Shared exact cosine retrieval for CLI, QA, TUI and evaluation."""
import math
from .config import TDocError, get_config, validate_question, validate_top_k
from .embedding import validate_vector
from .schema import Hit, SearchResult
from .store import Store


def cosine_similarity(left, right) -> float:
    left = validate_vector(left)
    right = validate_vector(right, len(left))
    # Scaling avoids overflow/underflow for finite but extreme values.
    a, b = max(map(abs, left)), max(map(abs, right))
    if a == 0 or b == 0:
        return 0.0
    left, right = [x/a for x in left], [x/b for x in right]
    denominator = math.sqrt(math.fsum(x*x for x in left)) * math.sqrt(math.fsum(x*x for x in right))
    return max(-1.0, min(1.0, math.fsum(x*y for x, y in zip(left, right)) / denominator))


def search(question, *, root, chunking="section", top_k=3, embedding, db_dir=None) -> SearchResult:
    question = validate_question(question)
    validate_top_k(top_k)
    config = get_config(root, chunking, embedding)
    try:
        with Store(config.database_path(db_dir), config.metadata, create=False) as store:
            chunks = store.chunks()
            dimensions = store.dimensions
        result = SearchResult(question=question, indexed=len(chunks))
        if not chunks:
            return result
        try:
            query = validate_vector(embedding.embed_query(question), dimensions)
        except TDocError:
            raise
        except Exception:
            raise TDocError("Query embedding provider failed") from None
        scored = [(cosine_similarity(query, c.vector), c) for c in chunks]
        scored.sort(key=lambda pair: (-pair[0], pair[1].file_path, pair[1].chunk_index))
        result.hits = [Hit(rank, c.id, c.file_path, c.section, score, c.text)
                       for rank, (score, c) in enumerate(scored[:top_k], 1)]
        result.top_score = result.hits[0].score
        return result
    except TDocError:
        raise
    except Exception:
        raise TDocError("Search failed; index may be corrupt or inaccessible") from None
