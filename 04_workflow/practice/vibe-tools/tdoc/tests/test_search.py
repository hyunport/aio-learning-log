import pytest
from tdoc.config import InputError, TDocError, get_config
from tdoc.embedding import FakeEmbedding
from tdoc.indexer import index_folder
from tdoc.search import cosine_similarity, search
from tdoc.store import Store


def test_known_cosines_zero_and_extremes():
    assert cosine_similarity([1,0],[1,0]) == 1
    assert cosine_similarity([1,0],[0,1]) == 0
    assert cosine_similarity([1,0],[-1,0]) == -1
    assert cosine_similarity([0,0],[1,0]) == 0
    assert cosine_similarity([1,1],[1,0]) == pytest.approx(2**-.5)
    assert cosine_similarity([1e308,1e308],[1e308,1e308]) == pytest.approx(1)
    with pytest.raises(TDocError): cosine_similarity([1,0],[1])


def test_ranking_ties_topk_and_full_text(root, db_dir, embedding):
    (root / "b.md").write_text("apple")
    (root / "a.md").write_text("apple")
    (root / "c.md").write_text("berry")
    index_folder(root, embedding=embedding, db_dir=db_dir)
    result = search("apple", root=root, top_k=5, embedding=embedding, db_dir=db_dir)
    assert [h.source for h in result.hits] == ["a.md", "b.md", "c.md"]
    assert [h.rank for h in result.hits] == [1,2,3]
    assert result.top_score == 1 and result.indexed == 3
    assert result.hits[0].text == "apple"
    assert len(search("apple", root=root, top_k=1, embedding=embedding, db_dir=db_dir).hits) == 1


def test_empty_db_does_not_embed(root, db_dir, embedding):
    index_folder(root, embedding=embedding, db_dir=db_dir)
    result = search("apple", root=root, embedding=embedding, db_dir=db_dir)
    assert result.hits == [] and result.top_score == result.indexed == 0
    assert embedding.query_calls == 0


def test_missing_db_does_not_create(root, db_dir, embedding):
    with pytest.raises(InputError, match="tdoc index"):
        search("apple", root=root, embedding=embedding, db_dir=db_dir)
    assert not db_dir.exists()


def test_query_dimension_mismatch(root, db_dir):
    class BadQuery(FakeEmbedding):
        def embed_query(self, text): return [1.]
    provider = BadQuery()
    (root / "a.md").write_text("apple")
    index_folder(root, embedding=provider, db_dir=db_dir)
    with pytest.raises(TDocError, match="dimension"):
        search("apple", root=root, embedding=provider, db_dir=db_dir)


def test_corrupt_vector_is_error_not_empty(root, db_dir, embedding):
    (root / "a.md").write_text("apple")
    stats = index_folder(root, embedding=embedding, db_dir=db_dir)
    config = get_config(root, "section", embedding)
    with Store(stats.db_path, config.metadata) as store:
        store.connection.execute("UPDATE chunks SET vector='[NaN]'")
        store.connection.commit()
    with pytest.raises(TDocError): search("apple", root=root, embedding=embedding, db_dir=db_dir)


def test_relative_sources_and_roots_are_isolated(root, db_dir, embedding):
    other = root.parent / "other"
    other.mkdir()
    (root / "sub").mkdir()
    (root / "a.md").write_text("apple")
    (root / "sub" / "a.md").write_text("apple")
    (other / "a.md").write_text("berry")
    first = index_folder(root, embedding=embedding, db_dir=db_dir)
    second = index_folder(other, embedding=embedding, db_dir=db_dir)
    assert first.db_path != second.db_path
    result = search("apple", root=root, embedding=embedding, db_dir=db_dir)
    assert [h.source for h in result.hits] == ["a.md", "sub/a.md"]
    assert search("apple", root=other, embedding=embedding, db_dir=db_dir).hits[0].text == "berry"


def test_tied_chunks_in_one_file_order_by_index(root, db_dir, embedding):
    (root / "a.md").write_text("## S\napple\n## S\napple\n")
    index_folder(root, embedding=embedding, db_dir=db_dir)
    hits = search("apple", root=root, embedding=embedding, db_dir=db_dir).hits
    assert [h.text for h in hits] == ["## S\napple\n", "## S\napple\n"]
    config = get_config(root, "section", embedding)
    with Store(config.database_path(db_dir), config.metadata) as store:
        assert [h.chunk_id for h in hits] == [c.id for c in store.chunks()]
