import subprocess
from types import SimpleNamespace

import pytest

from tman.man import SubprocessManRunner, clean_man_text, parse_man


@pytest.mark.parametrize("raw, clean", [
    ("b\bbo\bol\bld", "bold"), ("_\bX", "X"), ("X\b_", "X"),
    ("\x1b[31mhello\x1b[0m", "hello"),
    ("\x1b]8;;https://evil.test\x07link\x1b]8;;\x1b\\", "link"),
    ("\x1bPpayload\x1b\\safe", "safe"),
    ("\x00x\x7f\x85y", "xy"),
    ("\x9b31mhello\x9b0m", "hello"),
    ("DESCRIPTION\n    alpha-\n    betically", "DESCRIPTION\n    alphabetically"),
    ("DESCRIPTION\n    well-\n    known", "DESCRIPTION\n    well-known"),
    ("OPTIONS\n    --long-\n    option", "OPTIONS\n    --long-\n    option"),
    ("EXAMPLES\n    alpha-\n    betically", "EXAMPLES\n    alpha-\n    betically"),
])
def test_clean(raw, clean):
    assert clean_man_text(raw) == clean


def test_structured_man_translation_boundaries():
    raw = """TAR(1)                General Commands Manual                TAR(1)
NAME
    tar - archive files

SYNOPSIS
    tar [options] files

DESCRIPTION
    Store files in an archive.
    Keep their directory names.

OPTIONS
    -a, --all  Include all files.
        Keep hidden files too.

EXAMPLES
    tar xf archive.tar

SEE ALSO
    gzip(1), zip(1)

REPORTING BUGS
    Report problems to the authors.
"""
    doc = parse_man("tar", clean_man_text(raw)).value
    assert doc.command == "tar"
    assert all(b.unit is None for b in doc.blocks if b.kind in {"heading", "option", "synopsis", "code", "see_also", "blank"})
    assert any(b.kind == "option" and b.source == "-a, --all" for b in doc.blocks)
    assert any(b.unit and b.unit.kind == "man_option" and "Include all" in b.source for b in doc.blocks)
    assert any(b.display_label == "DESCRIPTION · 설명" for b in doc.blocks)
    assert any(b.unit and "Report problems" in b.source for b in doc.blocks)
    assert len({b.id for b in doc.blocks}) == len(doc.blocks)
    targets = [b for b in doc.blocks if b.unit]
    assert [b.target_ordinal for b in targets] == list(range(len(targets)))
    assert tuple(b.unit for b in targets) == doc.translation_units
    assert all(b.id == b.unit.id for b in targets)
    assert parse_man("tar", clean_man_text(raw)).value == doc


def test_large_man_450_targets_no_artificial_limit():
    text = "DESCRIPTION\n" + "\n\n".join(f"    Explain paragraph {i}." for i in range(450))
    doc = parse_man("tar", text).value
    assert len(doc.translation_units) == 450
    assert [b.target_ordinal for b in doc.blocks if b.unit] == list(range(450))


def test_parse_invalid():
    assert parse_man("../x", "text").error.code == "INVALID_COMMAND"
    assert parse_man("tar", "").error.code == "INVALID_RESPONSE"


async def test_man_runner_environment_and_no_shell(monkeypatch):
    seen = {}
    monkeypatch.setattr("tman.man.shutil.which", lambda name: "/usr/bin/man")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-private-test")
    def fake_run(args, **kwargs):
        seen.update(args=args, **kwargs)
        return SimpleNamespace(returncode=0, stdout="NAME\n    tar", stderr="")
    monkeypatch.setattr("tman.man.subprocess.run", fake_run)
    result = await SubprocessManRunner().run("tar", timeout=5)
    assert result.error is None
    assert seen["args"] == ["/usr/bin/man", "tar"]
    assert "shell" not in seen
    assert seen["env"]["MANPAGER"] == "cat"
    assert "OPENAI_API_KEY" not in seen["env"]


async def test_man_runner_missing_timeout_and_nonzero(monkeypatch):
    runner = SubprocessManRunner()
    monkeypatch.setattr("tman.man.shutil.which", lambda name: None)
    assert (await runner.run("tar", timeout=5)).error.code == "MAN_UNAVAILABLE"
    monkeypatch.setattr("tman.man.shutil.which", lambda name: "/usr/bin/man")
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("man", 5)
    monkeypatch.setattr("tman.man.subprocess.run", timeout)
    assert (await runner.run("tar", timeout=5)).error.code == "TIMEOUT"
    monkeypatch.setattr("tman.man.subprocess.run", lambda *a, **kw: SimpleNamespace(returncode=1, stdout="", stderr="sk-secret"))
    result = await runner.run("tar", timeout=5)
    assert result.error.code == "NOT_FOUND" and "sk-secret" not in result.error.message


def test_unindented_footer_does_not_turn_all_prose_into_code():
    doc = parse_man("tar", "DESCRIPTION\n       Archive files safely.\n\nmacOS 15.0                October 22, 2026").value
    assert any(u.source == "Archive files safely." for u in doc.translation_units)


def test_option_description_retains_kind_before_unindented_prose():
    doc = parse_man("tar", "OPTIONS\n    -a\n        Include all files.\n    Ordinary paragraph.").value
    assert next(u for u in doc.translation_units if "Include" in u.source).kind == "man_option"
    assert next(u for u in doc.translation_units if "Ordinary" in u.source).kind == "man_prose"
