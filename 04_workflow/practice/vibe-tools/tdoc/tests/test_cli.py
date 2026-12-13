import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock
import pytest
from tdoc.cli import main


def test_help_without_key(monkeypatch, capsys):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(SystemExit) as exc: main(["--help"])
    assert exc.value.code == 0
    assert "index" in capsys.readouterr().out


@pytest.mark.parametrize("args", [["search", "q", "--top-k", "0"], ["index", ".", "--chunking", "0"], ["ask", "q", "--min-score", "nan"]])
def test_invalid_arguments(args):
    with pytest.raises(SystemExit) as exc: main(args)
    assert exc.value.code == 2


def test_search_five_lines(root, db_dir, capsys):
    (root / "a.md").write_text("# Title\n" + "".join(f"## S{i}\napple {i}\n" for i in range(6)))
    common = ["--provider", "fake", "--db-dir", str(db_dir)]
    assert main(["index", str(root), *common]) == 0
    stats = json.loads(capsys.readouterr().out)
    assert stats["indexed_files"] == 1 and stats["indexed_chunks"] == 7
    assert main(["search", "apple", "--root", str(root), "--top-k", "5", *common]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 5
    assert all(len(row.split("\t")) == 4 for row in lines)
    assert all(len(row.split("\t")[1].split(".")[1]) == 4 for row in lines)


def test_folder_dispatch(root, monkeypatch):
    import tdoc.cli as cli
    launch = Mock()
    monkeypatch.setattr(cli, "launch_tui", launch)
    monkeypatch.setattr(cli, "_llm", lambda provider: "stub")
    assert main([str(root), "--provider", "fake"]) == 0
    assert launch.call_args.args == (root.resolve(),)
    assert launch.call_args.kwargs["top_k"] == 3


def test_missing_root_and_db_and_blank_question(root, db_dir, capsys):
    assert main(["index", str(root / "missing"), "--provider", "fake"]) == 2
    assert main(["search", "q", "--root", str(root), "--provider", "fake", "--db-dir", str(db_dir)]) == 2
    assert main(["search", "  ", "--root", str(root), "--provider", "fake"]) == 2
    assert capsys.readouterr().out == ""


def test_subprocess_reindex_and_deterministic_vectors(root, db_dir):
    (root / "a.md").write_text("apple apple berry")
    command = [sys.executable, "-c", "from tdoc import main; raise SystemExit(main())", "index", str(root), "--provider", "fake", "--db-dir", str(db_dir)]
    first = subprocess.run(command, capture_output=True, text=True, check=True)
    second = subprocess.run(command, capture_output=True, text=True, check=True)
    assert json.loads(first.stdout)["embedded_chunks"] == 1
    assert json.loads(second.stdout)["embedding_calls"] == 0
    query = [sys.executable, "-c", "from tdoc import main; raise SystemExit(main())", "search", "apple apple berry", "--root", str(root), "--provider", "fake", "--db-dir", str(db_dir)]
    assert subprocess.run(query, capture_output=True, text=True, check=True).stdout.split("\t")[1] == "1.0000"


def test_search_escapes_filename_and_section(root, db_dir, capsys):
    (root / "a\tb.md").write_text("## S\tT\napple")
    common = ["--provider", "fake", "--db-dir", str(db_dir)]
    assert main(["index", str(root), *common]) == 0
    capsys.readouterr()
    assert main(["search", "apple", "--root", str(root), *common]) == 0
    line = capsys.readouterr().out.strip()
    assert len(line.split("\t")) == 4
    assert "a\\tb.md" in line and "S\\tT" in line
