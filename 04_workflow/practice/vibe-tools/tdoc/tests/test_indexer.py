import os
import pytest
from tdoc.config import TDocError, get_config
from tdoc.embedding import FakeEmbedding
from tdoc.indexer import index_folder
from tdoc.search import search
from tdoc.store import Store


def test_unchanged_index_has_zero_embedding_calls(root, db_dir, embedding):
    (root / "a.md").write_text("# A\n## S\napple")
    first = index_folder(root, embedding=embedding, db_dir=db_dir)
    embedding.embed_query("separate query")
    second = index_folder(root, embedding=embedding, db_dir=db_dir)
    assert first.embedded_chunks == 2 and first.embedding_calls == 1
    assert second.embedded_chunks == second.embedding_calls == second.changed_files == 0
    assert second.skipped_files == 1 and second.indexed_chunks == 2
    assert embedding.document_calls == 1


def test_only_changed_file_embedded_even_same_stat(root, db_dir, embedding):
    a, b = root / "a.md", root / "b.md"
    a.write_text("apple")
    b.write_text("berry")
    index_folder(root, embedding=embedding, db_dir=db_dir)
    old = a.stat()
    a.write_text("grape")
    os.utime(a, ns=(old.st_atime_ns, old.st_mtime_ns))
    embedding.document_inputs.clear()
    stats = index_folder(root, embedding=embedding, db_dir=db_dir)
    assert embedding.document_inputs == ["grape"]
    assert stats.changed_files == stats.skipped_files == stats.embedded_chunks == stats.embedding_calls == 1
    assert stats.indexed_chunks == 2


def test_deleted_and_empty_files_do_not_embed(root, db_dir, embedding):
    path = root / "a.md"
    path.write_text("apple")
    index_folder(root, embedding=embedding, db_dir=db_dir)
    path.unlink()
    (root / "empty.md").write_text(" \n")
    stats = index_folder(root, embedding=embedding, db_dir=db_dir)
    assert stats.deleted_files == stats.indexed_files == 1
    assert stats.embedding_calls == stats.embedded_chunks == stats.indexed_chunks == 0
    assert search("apple", root=root, embedding=embedding, db_dir=db_dir).hits == []


def test_embedding_failure_preserves_old_file(root, db_dir):
    class Provider(FakeEmbedding):
        broken = False
        def embed_documents(self, texts):
            if self.broken: raise RuntimeError("sensitive remote error")
            return super().embed_documents(texts)
    embedding = Provider()
    path = root / "a.md"
    path.write_text("old apple")
    stats = index_folder(root, embedding=embedding, db_dir=db_dir)
    config = get_config(root, "section", embedding)
    with Store(stats.db_path, config.metadata) as store: original_hashes = store.file_hashes()
    path.write_text("new banana")
    embedding.broken = True
    with pytest.raises(TDocError, match="provider failed"):
        index_folder(root, embedding=embedding, db_dir=db_dir)
    with Store(stats.db_path, config.metadata) as store:
        assert store.file_hashes() == original_hashes
        assert store.chunks()[0].text == "old apple"


def test_decode_failure_does_not_delete_old_files(root, db_dir, embedding):
    a = root / "a.md"
    a.write_text("old")
    stats = index_folder(root, embedding=embedding, db_dir=db_dir)
    a.unlink()
    (root / "bad.md").write_bytes(b"\xff")
    with pytest.raises(TDocError, match="UTF-8"):
        index_folder(root, embedding=embedding, db_dir=db_dir)
    config = get_config(root, "section", embedding)
    with Store(stats.db_path, config.metadata) as store: assert store.counts() == (1,1)


def test_recursive_exclusions_and_symlinks(root, db_dir, embedding):
    sub = root / "sub"
    sub.mkdir()
    (sub / "a.md").write_text("apple")
    for name in (".git", ".venv", ".tdoc"):
        excluded = root / name
        excluded.mkdir()
        (excluded / "b.md").write_text("excluded")
    (root / "alias.md").symlink_to(sub / "a.md")
    (root / "alias").symlink_to(sub, target_is_directory=True)
    (root / "other.txt").write_text("ignored")
    stats = index_folder(root, embedding=embedding, db_dir=db_dir)
    assert stats.indexed_files == 1
    assert search("apple", root=root, embedding=embedding, db_dir=db_dir).hits[0].source == "sub/a.md"


def test_unchanged_skips_chunking(root, db_dir, embedding, monkeypatch):
    import tdoc.indexer as indexer
    (root / "a.md").write_text("apple")
    index_folder(root, embedding=embedding, db_dir=db_dir)
    def unexpected(*args, **kwargs): raise AssertionError("unchanged file was parsed")
    monkeypatch.setattr(indexer, "chunk_text", unexpected)
    stats = index_folder(root, embedding=embedding, db_dir=db_dir)
    assert stats.skipped_files == 1


def test_wrong_vector_count_preserves_file(root, db_dir, embedding, monkeypatch):
    (root / "a.md").write_text("old apple")
    stats = index_folder(root, embedding=embedding, db_dir=db_dir)
    (root / "a.md").write_text("new berry")
    monkeypatch.setattr(embedding, "embed_documents", lambda texts: [])
    with pytest.raises(TDocError, match="number of vectors"):
        index_folder(root, embedding=embedding, db_dir=db_dir)
    config = get_config(root, "section", embedding)
    with Store(stats.db_path, config.metadata) as store:
        assert store.chunks()[0].text == "old apple"
