import pytest
from tdoc.config import InputError, database_path, normalize_chunking, validate_min_score, validate_top_k
from tdoc.embedding import FakeEmbedding, OpenAIEmbedding


def test_database_isolation(root, db_dir):
    other = root / "other"
    other.mkdir()
    def path(folder=root, mode="section", provider=None):
        return database_path(folder, chunking=mode, embedding=provider or FakeEmbedding(), db_dir=db_dir)
    paths = {path(), path(mode=200), path(folder=other), path(provider=OpenAIEmbedding()), path(provider=FakeEmbedding(32))}
    assert len(paths) == 5
    assert path(mode="0200") == path(mode=200)
    assert not db_dir.exists()


@pytest.mark.parametrize("value", [0, -1, True, False, 1.2, "0", "-3", "garbage", "200.0", "２００"])
def test_invalid_chunking(value):
    with pytest.raises(InputError): normalize_chunking(value)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -2, 2, True])
def test_invalid_min_score(value):
    with pytest.raises(InputError): validate_min_score(value)


@pytest.mark.parametrize("value", [0, -1, True, 1.5])
def test_invalid_top_k(value):
    with pytest.raises(InputError): validate_top_k(value)
