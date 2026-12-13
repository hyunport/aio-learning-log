"""Read bytes for hashes; parse/embed only changed files."""
import hashlib
import os
from pathlib import Path
from .chunker import chunk_text
from .config import TDocError, get_config
from .embedding import validate_vector
from .schema import IndexStats
from .store import Store

EXCLUDED = {".git", ".venv", ".tdoc"}


def _scan(root):
    def fail(error):
        raise error
    found = {}
    for directory, dirs, files in os.walk(root, followlinks=False, onerror=fail):
        directory = Path(directory)
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED and not (directory / d).is_symlink())
        for name in sorted(files):
            path = directory / name
            if path.suffix == ".md" and not path.is_symlink():
                found[path.relative_to(root).as_posix()] = path.read_bytes()
    return dict(sorted(found.items()))


def index_folder(root, *, chunking="section", embedding, db_dir=None) -> IndexStats:
    config = get_config(root, chunking, embedding)
    db_path = config.database_path(db_dir)
    stats = IndexStats(str(config.root), str(db_path), config.chunking)
    try:
        files = _scan(config.root)  # Complete traversal before any stale-file deletion.
        with Store(db_path, config.metadata) as store:
            previous = store.file_hashes()
            for source, raw in files.items():
                digest = hashlib.sha256(raw).hexdigest()
                if previous.get(source) == digest:
                    stats.skipped_files += 1
                    continue
                try:
                    text = raw.decode("utf-8")
                except UnicodeError:
                    raise TDocError("A Markdown file is not valid UTF-8; previous index retained") from None
                chunks = chunk_text(text, source, config.chunking)
                if chunks:
                    before = getattr(embedding, "document_calls", None)
                    try:
                        vectors = embedding.embed_documents([c.text for c in chunks])
                    except TDocError:
                        raise
                    except Exception:
                        raise TDocError("Embedding provider failed; previous file index retained") from None
                    if len(vectors) != len(chunks):
                        raise TDocError("Embedding provider returned the wrong number of vectors")
                    for chunk, vector in zip(chunks, vectors):
                        chunk.vector = validate_vector(vector, config.dimensions)
                    stats.embedded_chunks += len(chunks)
                    after = getattr(embedding, "document_calls", None)
                    stats.embedding_calls += after - before if before is not None and after is not None else 1
                store.replace_file(source, digest, chunks)
                stats.changed_files += 1
            deleted = previous.keys() - files.keys()
            store.delete_files(deleted)
            stats.deleted_files = len(deleted)
            stats.indexed_files, stats.indexed_chunks = store.counts()
    except TDocError:
        raise
    except Exception:
        raise TDocError("Indexing failed; check document access and SQLite storage") from None
    return stats
