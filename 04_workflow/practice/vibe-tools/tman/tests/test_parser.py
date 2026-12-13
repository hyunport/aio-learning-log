import pytest

from tman.contracts import SourceInfo
from tman.parser import normalize_command, parse_tldr, protected_tokens, render_command


@pytest.mark.parametrize("value, expected", [(" TAR ", "tar"), ("git-commit", "git-commit"), ("7z", "7z"), ("a_b.c+", "a_b.c+")])
def test_normalize(value, expected):
    assert normalize_command(value).value == expected


@pytest.mark.parametrize("value", ["", "..", "../tar", "/bin/tar", "foo\\bar", "tar;curl", "$(id)", "git status", "x\x00", "x\nq", "écho", None])
def test_reject_unsafe_commands(value):
    assert normalize_command(value).error.code == "INVALID_COMMAND"


def test_parse_structure_and_stable_ids(markdown, source):
    page = parse_tldr(markdown, source=source).value
    assert page.raw_markdown == markdown
    assert page.source == source
    assert page.descriptions[0].source == "Archiving utility using gzipped files."
    assert page.more_info_urls == ("https://www.gnu.org/software/tar/",)
    assert len(page.examples) == 2
    assert page.examples[0].description.source == "Create an archive with `--output`"
    assert page.examples[0].description.protected_tokens == ("`--output`",)
    assert page.examples[0].command.raw.startswith("tar {{")
    assert parse_tldr(markdown, source=source).value == page
    assert parse_tldr(markdown + "\n", source=source).value.document_id != page.document_id
    assert parse_tldr(markdown, source=SourceInfo("ko", "common", source.url)).value.document_id != page.document_id


def test_render_spans_and_copy_are_unicode_offsets():
    raw = "tar {{[-o|--output]}} {{경로/파일.tar}} {{file1 file2}} --force"
    rendered = render_command(raw)
    assert rendered.raw == raw
    assert rendered.display == "tar --output 경로/파일.tar file1 file2 --force"
    assert rendered.copy == rendered.display
    assert [(s.start, s.end) for s in rendered.spans] == sorted((s.start, s.end) for s in rendered.spans)
    assert all(0 <= s.start < s.end <= len(rendered.display) for s in rendered.spans)
    assert all(a.end <= b.start for a, b in zip(rendered.spans, rendered.spans[1:]))
    assert any(rendered.display[s.start:s.end] == "경로/파일.tar" and s.kind == "placeholder" for s in rendered.spans)
    assert any(rendered.display[s.start:s.end] == "--force" and s.kind == "option" for s in rendered.spans)
    assert any(rendered.display[s.start:s.end] == "tar" and s.kind == "command" for s in rendered.spans)


def test_render_controls_never_copied():
    text = render_command("$ \x1b[31mtar\x1b[0m {{file}}\x1b]52;c;evil\x07")
    assert text.copy == "tar file"
    assert "\x1b" not in text.copy


def test_token_order_and_duplicates():
    source = "Use `x` then {{p}} with `x` and --all at /tmp/a"
    assert protected_tokens(source) == ("`x`", "{{p}}", "`x`", "--all", "/tmp/a")


def test_empty_examples_and_ignored_unpaired_code(source):
    result = parse_tldr("# tar\n`unpaired`\n\n```sh\n# fake-title\n```", source=source)
    assert result.error is None
    assert result.value.examples == ()


@pytest.mark.parametrize("body", ["", "<html>error</html>", "description only", "# ../bad"])
def test_bad_documents_are_failures(body, source):
    assert parse_tldr(body, source=source).error.code == "INVALID_RESPONSE"


@pytest.mark.parametrize("value", ["tar\n", "\ntar", "\ttar"])
def test_outer_controls_not_normalized_away(value):
    assert normalize_command(value).error.code == "INVALID_COMMAND"


def test_long_option_style_and_terminal_control_strings():
    command = render_command("tar {{[-o|--output]}} {{file}}")
    assert any(command.display[s.start:s.end] == "--output" and s.kind == "option" for s in command.spans)
    assert render_command("tar\x1bPpayload\x1b\\ file").copy == "tar file"
    assert render_command("tar\x1b]52;c;unterminated").copy == "tar"


def test_bare_filenames_and_c1_sequences_protected():
    assert protected_tokens("Open config.toml and archive.tar.gz") == ("config.toml", "archive.tar.gz")
    assert render_command("\x9b31mtar\x9b0m {{file}}").copy == "tar file"
