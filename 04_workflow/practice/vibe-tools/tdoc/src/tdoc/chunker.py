"""Lossless Markdown slices, either by ## section or Unicode character count."""
import hashlib
import re
from .config import normalize_chunking
from .schema import Chunk

HEADINGS = re.compile(r"^## ([^\r\n]*)", re.MULTILINE)


def chunk_text(text: str, file_path: str, chunking="section") -> list[Chunk]:
    mode = normalize_chunking(chunking)
    if not text.strip():
        return []
    headings = list(HEADINGS.finditer(text))
    if mode == "section":
        starts = sorted({0, *(h.start() for h in headings)})
        # Keep leading whitespace attached to the first real section.
        if len(starts) > 1 and not text[:starts[1]].strip():
            starts.pop(1)
    else:
        starts = list(range(0, len(text), mode))
    chunks = []
    heading_index = -1
    for index, start in enumerate(starts, 1):
        while heading_index + 1 < len(headings) and headings[heading_index + 1].start() <= start:
            heading_index += 1
        section = headings[heading_index].group(1).strip() if heading_index >= 0 else "(본문)"
        end = starts[index] if index < len(starts) else len(text)
        piece = text[start:end]
        if mode == "section" and heading_index < 0:
            first = HEADINGS.search(piece)
            if first and not piece[:first.start()].strip():
                section = first.group(1).strip()
        identity = f"{file_path}\0{mode}\0{index}"
        chunks.append(Chunk(hashlib.sha256(identity.encode()).hexdigest(), file_path,
                            section, piece, index))
    return chunks
