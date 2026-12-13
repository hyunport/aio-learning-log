import json

from tver.cli import main
from test_engine import workflow


def test_json_diff_and_exit_codes(tmp_path, capsys):
    a = tmp_path / "a.json"
    b = tmp_path / "b.json"
    a.write_text(json.dumps(workflow()), encoding="utf-8")
    changed = workflow()
    changed["nodes"][0]["parameters"]["path"] = "two"
    b.write_text(json.dumps(changed), encoding="utf-8")
    assert main(["--json", "diff", str(a), str(a)]) == 0
    assert json.loads(capsys.readouterr().out)["changed"] is False
    assert main(["--json", "diff", str(a), str(b)]) == 1
    assert json.loads(capsys.readouterr().out)["summary"].startswith("1 change(s)")
    assert main(["--json", "diff", str(a), str(tmp_path / "missing.json")]) == 2
    assert "error" in json.loads(capsys.readouterr().err)


def test_secret_save_refused_and_folder_skips_other_json(tmp_path, capsys):
    folder = tmp_path / "work"
    folder.mkdir()
    repo = tmp_path / "repo"
    key = "sk-proj-" + "A1" * 20
    secret = workflow()
    secret["nodes"][0]["parameters"]["apiKey"] = key
    (folder / "secret.json").write_text(json.dumps(secret), encoding="utf-8")
    assert main(["--repo", str(repo), "save", str(folder / "secret.json")]) == 2
    assert key not in capsys.readouterr().err
    assert not repo.exists()

    (folder / "secret.json").unlink()
    (folder / "helpdesk.json").write_text(json.dumps(workflow()), encoding="utf-8")
    (folder / "cases.json").write_text(json.dumps({"cases": []}), encoding="utf-8")
    assert main(["--repo", str(repo), "--json", "save", str(folder)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert len(result["files"]) == 1
    assert result["skipped"] == ["cases.json"]
