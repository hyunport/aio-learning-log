import pytest
from tdoc.config import TDocError, get_config
from tdoc.schema import Chunk
from tdoc.store import Store


def test_reopen_preserves_vectors(root, db_dir, embedding):
    config = get_config(root, "section", embedding)
    path = config.database_path(db_dir)
    vector = embedding.embed_query("apple")
    chunk = Chunk("id", "a.md", "S", "raw\r\n", 1, vector)
    with Store(path, config.metadata) as store:
        store.replace_file("a.md", "hash", [chunk])
    with Store(path, config.metadata, create=False) as store:
        assert store.chunks() == [chunk]
        assert store.file_hashes() == {"a.md": "hash"}
        assert store.counts() == (1, 1)
        assert store.dimensions == len(vector)


def test_atomic_sql_failure_and_cascade(root, db_dir, embedding):
    config = get_config(root, "section", embedding)
    vector = embedding.embed_query("apple")
    with Store(config.database_path(db_dir), config.metadata) as store:
        original = Chunk("id", "a.md", "S", "old", 1, vector)
        store.replace_file("a.md", "old-hash", [original])
        broken = [Chunk("duplicate", "a.md", "S", "new", i, vector) for i in (1,2)]
        with pytest.raises(Exception): store.replace_file("a.md", "new-hash", broken)
        assert store.file_hashes() == {"a.md": "old-hash"}
        assert store.chunks() == [original]
        store.delete_files(["a.md"])
        assert store.counts() == (0,0)


def test_metadata_mismatch(root, db_dir, embedding):
    config = get_config(root, "section", embedding)
    path = config.database_path(db_dir)
    with Store(path, config.metadata): pass
    with pytest.raises(TDocError, match="metadata"):
        Store(path, {**config.metadata, "chunking": 200}, create=False)


def test_existing_index_missing_metadata_rejected(root, db_dir, embedding):
    config = get_config(root, "section", embedding)
    path = config.database_path(db_dir)
    with Store(path, config.metadata) as store:
        store.connection.execute("DELETE FROM meta WHERE key='config'")
        store.connection.commit()
    with pytest.raises(TDocError, match="metadata"):
        Store(path, config.metadata)
