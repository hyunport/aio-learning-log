from pathlib import Path

from tscan.engine import preview, scan_folder, scan_text


def test_find_and_mask_without_false_positives(tmp_path: Path) -> None:
    key = "sk-" + "test-" + "a" * 20
    phone = "010-" + "0000-0000"
    email = "test" + "@example.com"
    rrn = "900101-" + "1000000"
    source = tmp_path / "sample.txt"
    source.write_text("\n".join([key, phone, email, rrn, "2026-10-27", "202610271234", "1.0.10-20261027"]))
    report = scan_folder(tmp_path)
    assert {item.kind for item in report.findings} == {"openai_key", "phone", "email", "rrn"}
    assert [item.line for item in report.findings] == [1, 2, 3, 4]
    assert all(value not in str(report) for value in (key, phone, email, rrn))


def test_env_copy_and_preview_mask_all_lines(tmp_path: Path) -> None:
    value = "abc" + "123def456"
    (tmp_path / ".env").write_text("TOKEN=" + value)
    (tmp_path / "copy.txt").write_text("before\nTOKEN=" + value + "\nafter " + "test" + "@example.com")
    report = scan_folder(tmp_path)
    item = next(item for item in report.findings if item.kind == "env_value")
    assert item.path == "copy.txt" and item.line == 2
    assert value not in str(report)
    from tscan.engine import env_values_from_text
    lines = preview(tmp_path, item, env_values_from_text((tmp_path / ".env").read_text()))
    assert value not in "\n".join(lines)
    assert ("test" + "@example.com") not in "\n".join(lines)


def test_skip_binary_and_large(tmp_path: Path) -> None:
    (tmp_path / "binary").write_bytes(b"x\x00y")
    (tmp_path / "large").write_bytes(b"x" * 1_000_001)
    (tmp_path / "node_modules").mkdir()
    report = scan_folder(tmp_path)
    assert report.scanned == 0
    assert report.skipped == 3


def test_scan_text_results_have_no_raw_match() -> None:
    value = "sk-" + "a" * 24
    findings = scan_text(value, "x.txt")
    assert len(findings) == 1
    assert value not in repr(findings)
