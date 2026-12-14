"""PDF에서 텍스트를 추출하고 Chunk·Embedding을 pgvector에 저장한다."""

import sys
from importlib import import_module
from pathlib import Path

from pypdf import PdfReader

chunk_text = import_module("01_chunking").chunk_text
embed = import_module("02_embeddings").embed
save_chunks = import_module("04_pgvector_store").save_chunks


def read_pdf(path: Path) -> str:
    return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)


if __name__ == "__main__":
    pdf_path = Path(sys.argv[1])
    chunks = chunk_text(read_pdf(pdf_path))
    save_chunks(pdf_path.name, chunks, embed(chunks))
    print(f"indexed={len(chunks)}")

