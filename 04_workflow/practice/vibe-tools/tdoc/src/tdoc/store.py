"""Thread-local SQLite connections and atomic per-file replacement."""
import json
from pathlib import Path
import sqlite3
from .config import InputError, TDocError, canonical_json
from .embedding import validate_vector
from .schema import Chunk


class Store:
    def __init__(self, path, metadata: dict, *, create=True):
        self.path = Path(path)
        self.metadata = metadata
        new_database = not self.path.exists()
        if not create and not self.path.is_file():
            raise InputError("Index is missing; run tdoc index <folder> with the same settings")
        self.connection = None
        try:
            if create:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.connection = sqlite3.connect(self.path)
            else:
                self.connection = sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)
            self.connection.execute("PRAGMA foreign_keys=ON")
            if create:
                self.connection.executescript('''
                    CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                    CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, content_hash TEXT NOT NULL);
                    CREATE TABLE IF NOT EXISTS chunks (
                        id TEXT PRIMARY KEY, file_path TEXT NOT NULL REFERENCES files(path) ON DELETE CASCADE,
                        section TEXT NOT NULL, chunk_index INTEGER NOT NULL, text TEXT NOT NULL, vector TEXT NOT NULL);
                    CREATE INDEX IF NOT EXISTS chunks_file ON chunks(file_path);
                ''')
            row = self.connection.execute("SELECT value FROM meta WHERE key='config'").fetchone()
            expected = canonical_json(metadata)
            if row is None and create and new_database:
                with self.connection:
                    self.connection.execute("INSERT INTO meta VALUES ('config', ?)", (expected,))
            elif row is None or row[0] != expected:
                raise TDocError("Index metadata mismatch; rebuild with the matching settings")
            recorded_dimensions = self.dimensions
            if metadata.get("dimensions") is not None and recorded_dimensions != metadata["dimensions"]:
                raise TDocError("Stored embedding dimensions do not match index metadata")
        except Exception:
            self.close()
            raise TDocError("Cannot open index or index metadata mismatch") from None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    def file_hashes(self) -> dict[str, str]:
        return dict(self.connection.execute("SELECT path, content_hash FROM files ORDER BY path"))

    @property
    def dimensions(self):
        row = self.connection.execute("SELECT value FROM meta WHERE key='vector_dimensions'").fetchone()
        return int(row[0]) if row else self.metadata.get("dimensions")

    def replace_file(self, path: str, content_hash: str, chunks: list[Chunk]):
        vectors = [validate_vector(c.vector, self.dimensions) for c in chunks]
        if vectors and any(len(v) != len(vectors[0]) for v in vectors):
            raise TDocError("Inconsistent embedding dimensions")
        if any(c.file_path != path for c in chunks):
            raise TDocError("Chunk source does not match file")
        with self.connection:
            self.connection.execute("INSERT INTO files VALUES (?, ?) ON CONFLICT(path) DO UPDATE SET content_hash=excluded.content_hash", (path, content_hash))
            self.connection.execute("DELETE FROM chunks WHERE file_path=?", (path,))
            if vectors:
                self.connection.execute("INSERT OR IGNORE INTO meta VALUES ('vector_dimensions', ?)", (str(len(vectors[0])),))
            self.connection.executemany("INSERT INTO chunks VALUES (?, ?, ?, ?, ?, ?)",
                [(c.id, c.file_path, c.section, c.chunk_index, c.text, canonical_json(v)) for c, v in zip(chunks, vectors)])

    def delete_files(self, paths):
        with self.connection:
            self.connection.executemany("DELETE FROM files WHERE path=?", [(p,) for p in paths])

    def counts(self) -> tuple[int, int]:
        return (self.connection.execute("SELECT COUNT(*) FROM files").fetchone()[0],
                self.connection.execute("SELECT COUNT(*) FROM chunks").fetchone()[0])

    def chunks(self) -> list[Chunk]:
        rows = self.connection.execute("SELECT id,file_path,section,text,chunk_index,vector FROM chunks ORDER BY file_path,chunk_index")
        try:
            return [Chunk(*row[:5], vector=validate_vector(json.loads(row[5]), self.dimensions)) for row in rows]
        except (ValueError, TypeError):
            raise TDocError("Corrupt stored embedding vector") from None
