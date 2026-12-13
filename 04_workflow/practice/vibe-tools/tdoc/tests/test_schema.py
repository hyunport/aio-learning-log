from dataclasses import asdict
from tdoc.schema import Chunk, Hit, QAResult, SearchResult, IndexStats


def test_shared_models_preserve_contract():
    chunk = Chunk("id", "a.md", "S", "raw\n", 1)
    hit = Hit(1, chunk.id, chunk.file_path, chunk.section, .5, chunk.text)
    result = SearchResult("q", [hit], .5, 1)
    assert result.hits[0].text == "raw\n"
    assert chunk.vector is None
    qa = QAResult("q", "answer [1]", .5)
    qa.hits.append(hit)
    assert QAResult("q", "a", 0).hits == []
    assert asdict(IndexStats("root", "db", "section"))["embedding_calls"] == 0
