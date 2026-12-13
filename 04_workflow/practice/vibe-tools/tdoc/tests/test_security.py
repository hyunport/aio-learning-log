from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock
import pytest
from tdoc.cli import main
from tdoc.config import TDocError
from tdoc.embedding import FakeEmbedding, OpenAIEmbedding
from tdoc.indexer import index_folder

SENTINEL = "sentinel-credential-never-persist-this"


def test_import_without_client_or_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    result = subprocess.run([sys.executable, "-c", "import sys; import tdoc; import tdoc.embedding; import tdoc.cli; assert 'openai' not in sys.modules"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_sentinel_not_in_storage_or_output(root, db_dir, monkeypatch, capsys):
    monkeypatch.setenv("OPENAI_API_KEY", SENTINEL)
    (root / "a.md").write_text("safe apple")
    assert main(["index", str(root), "--provider", "fake", "--db-dir", str(db_dir)]) == 0
    captured = capsys.readouterr()
    assert SENTINEL not in captured.out + captured.err
    assert all(SENTINEL.encode() not in p.read_bytes() for p in db_dir.iterdir() if p.is_file())


def test_provider_error_redacts_secret(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", SENTINEL)
    provider = OpenAIEmbedding()
    provider._client = Mock()
    provider._client.embeddings.create.side_effect = RuntimeError(SENTINEL)
    with pytest.raises(TDocError) as exc: provider.embed_query("q")
    assert SENTINEL not in str(exc.value)


def test_cli_does_not_print_provider_exception(root, monkeypatch, capsys):
    import tdoc.cli as cli
    monkeypatch.setattr(cli, "index_folder", Mock(side_effect=RuntimeError(SENTINEL)))
    assert main(["index", str(root), "--provider", "fake"]) == 1
    captured = capsys.readouterr()
    assert captured.out == "" and SENTINEL not in captured.err


def test_generated_artifacts_ignored():
    repo = Path(__file__).resolve().parents[1]
    files = [".tdoc/test.sqlite", "test.sqlite-wal", "test.sqlite-shm", "test.sqlite-journal", "runs/result.txt", ".env"]
    result = subprocess.run(["git", "check-ignore", *files], cwd=repo, capture_output=True, text=True)
    assert result.returncode == 0
    assert set(result.stdout.splitlines()) == set(files)
