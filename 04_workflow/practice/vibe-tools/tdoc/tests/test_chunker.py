import pytest
from tdoc.chunker import chunk_text


def test_sections_preserve_preamble_and_crlf():
    text = "# Title\r\nintro\r\n## First\r\nbody\r\n## Second\r\nend\r\n"
    chunks = chunk_text(text, "folder/a.md")
    assert [c.section for c in chunks] == ["(본문)", "First", "Second"]
    assert "".join(c.text for c in chunks) == text
    assert [c.chunk_index for c in chunks] == [1, 2, 3]
    assert all(c.file_path == "folder/a.md" for c in chunks)
    assert [c.id for c in chunks] == [c.id for c in chunk_text(text, "folder/a.md")]
    assert chunks[0].id != chunk_text(text, "else/a.md")[0].id


@pytest.mark.parametrize("text", ["plain body", "## Header\nbody", " \n## Header\nbody", "### Not a section\nbody"])
def test_headingless_and_leading_whitespace(text):
    chunks = chunk_text(text, "a.md")
    assert len(chunks) == 1
    assert chunks[0].text == text


@pytest.mark.parametrize("text", ["", " \r\n\t"])
def test_empty(text):
    assert chunk_text(text, "a.md") == []


def test_unicode_fixed_size_remainder_and_section():
    text = "앞머리\n## 제목\n" + "한😀" * 202
    chunks = chunk_text(text, "a.md", 200)
    assert [len(c.text) for c in chunks] == [200, 200, len(text)-400]
    assert "".join(c.text for c in chunks) == text
    assert chunks[0].section == "(본문)"
    assert chunks[1].section == "제목"
