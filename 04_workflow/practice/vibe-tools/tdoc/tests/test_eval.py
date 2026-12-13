import json
from pathlib import Path
import pytest

from tdoc.config import InputError
from tdoc.eval import evaluate, format_report, load_questions
from tdoc.llm import FakeLLM
from tdoc.schema import Hit, SearchResult

REPO_ROOT = Path(__file__).resolve().parents[1]
QUESTIONS_YAML = REPO_ROOT / "questions.yaml"
LAB_CASE_JSON = Path("/Users/k5h00/port-aio/aio-01d4-stu/Last3Mon/71/cases/retrieval-doc.json")
LAB_DOCS_DIR = Path("/Users/k5h00/port-aio/aio-01d4-stu/Last3Mon/71/data-api/data/docs")


def test_reference_questions_preserved():
    assert QUESTIONS_YAML.is_file()
    raw_cases = json.loads(LAB_CASE_JSON.read_text(encoding="utf-8"))["cases"]
    specs, sha256_hex = load_questions(QUESTIONS_YAML, root=LAB_DOCS_DIR)

    assert len(sha256_hex) == 64
    assert len(raw_cases) == 24
    assert len(specs) == 24

    expected_pairs = [
        (c["body"]["question"], c["expect"]["equals"]["hits.0.source"] + ".md")
        for c in raw_cases
    ]
    actual_pairs = [(s.question, s.expected_source) for s in specs]
    assert actual_pairs == expected_pairs

    unique_sources = {s.expected_source for s in specs}
    assert len(unique_sources) == 8
    for src in unique_sources:
        assert src.endswith(".md")
        assert (LAB_DOCS_DIR / src).is_file()


def test_doc_at_1_three_of_four_and_zero_llm_calls(root, db_dir, embedding, tmp_path, monkeypatch):
    for name in ("a.md", "b.md", "c.md", "d.md"):
        (root / name).write_text(f"# {name}\n본문 {name}\n", encoding="utf-8")

    q_file = tmp_path / "q4.yaml"
    q_file.write_text(
        "\n".join(
            [
                "questions:",
                '  - question: "질문 1"',
                '    expected_source: "a.md"',
                '  - question: "질문 2"',
                '    expected_source: "b.md"',
                '  - question: "질문 3"',
                '    expected_source: "c.md"',
                '  - question: "질문 4"',
                '    expected_source: "d.md"',
            ]
        ),
        encoding="utf-8",
    )

    llm = FakeLLM("절대 호출되면 안 됨 [1]")
    monkeypatch.setattr("tdoc.llm.OpenAILLM.generate", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("LLM must not be called in eval")))

    search_calls: list[tuple[str, int]] = []
    outcomes = {
        "질문 1": [Hit(1, "a#1", "a.md", "(본문)", 0.9, "a")],
        "질문 2": [Hit(1, "b#1", "b.md", "(본문)", 0.8, "b")],
        "질문 3": [Hit(1, "c#1", "c.md", "(본문)", 0.7, "c")],
        "질문 4": [Hit(1, "a#1", "a.md", "(본문)", 0.4, "wrong")],
    }

    def fake_search(question, *, root, chunking, top_k, embedding, db_dir):
        search_calls.append((question, top_k))
        hits = outcomes[question]
        return SearchResult(question=question, hits=hits, top_score=hits[0].score if hits else 0.0, indexed=4)

    report = evaluate(
        q_file,
        root=root,
        chunking="section",
        embedding=embedding,
        db_dir=db_dir,
        search_fn=fake_search,
    )

    assert llm.call_count == 0
    assert len(search_calls) == 4
    assert all(k == 1 for _, k in search_calls)
    assert report.correct == 3
    assert report.total == 4
    assert report.score_ratio == "3/4"
    assert report.percentage == "75.0%"
    assert report.summary == "3 / 4 (75.0%)"
    text = format_report(report)
    assert "3 / 4 (75.0%)" in text
    assert "3/4" in text


def test_empty_search_results_preserve_denominator(root, db_dir, embedding, tmp_path):
    (root / "a.md").write_text("# A\n내용\n", encoding="utf-8")
    q_file = tmp_path / "q2.yaml"
    q_file.write_text(
        "\n".join(
            [
                "questions:",
                '  - question: "있음"',
                '    expected_source: "a.md"',
                '  - question: "빈결과"',
                '    expected_source: "a.md"',
            ]
        ),
        encoding="utf-8",
    )

    def fake_search(question, **kwargs):
        if question == "있음":
            return SearchResult(question=question, hits=[Hit(1, "a#1", "a.md", "(본문)", 0.9, "내용")], top_score=0.9, indexed=1)
        return SearchResult(question=question, hits=[], top_score=0.0, indexed=0)

    report = evaluate(q_file, root=root, chunking="section", embedding=embedding, db_dir=db_dir, search_fn=fake_search)
    assert report.correct == 1
    assert report.total == 2
    assert report.items[1].actual_source is None
    assert report.items[1].correct is False


def test_missing_expected_source_file_raises_input_error(root, db_dir, embedding, tmp_path):
    (root / "existing.md").write_text("# 있음\n내용\n", encoding="utf-8")
    q_file = tmp_path / "bad.yaml"
    q_file.write_text(
        "\n".join(
            [
                "questions:",
                '  - question: "없는 파일 질문"',
                '    expected_source: "missing-policy.md"',
            ]
        ),
        encoding="utf-8",
    )

    with pytest.raises(InputError):
        evaluate(q_file, root=root, chunking="section", embedding=embedding, db_dir=db_dir)


def test_two_chunking_settings_use_separate_dbs_and_same_hashes(root, db_dir, embedding, tmp_path):
    (root / "password-policy.md").write_text("## 길이\n비밀번호는 최소 12자 이상이어야 합니다.\n", encoding="utf-8")
    (root / "privacy.md").write_text("## 파기\n출력한 고객 명단은 파쇄기로 즉시 파기합니다.\n", encoding="utf-8")

    q_file = tmp_path / "q.yaml"
    q_file.write_text(
        "\n".join(
            [
                "questions:",
                '  - question: "비밀번호 최소 길이"',
                '    expected_source: "password-policy.md"',
                '  - question: "출력한 고객 명단 파기"',
                '    expected_source: "privacy.md"',
            ]
        ),
        encoding="utf-8",
    )

    rep_sec = evaluate(q_file, root=root, chunking="section", embedding=embedding, db_dir=db_dir)
    rep_200 = evaluate(q_file, root=root, chunking=200, embedding=embedding, db_dir=db_dir)

    assert rep_sec.db_path != rep_200.db_path
    assert Path(rep_sec.db_path).is_file()
    assert Path(rep_200.db_path).is_file()
    assert rep_sec.questions_sha256 == rep_200.questions_sha256
    assert rep_sec.corpus_sha256 == rep_200.corpus_sha256
    assert rep_sec.model == rep_200.model
    assert rep_sec.total == 2 and rep_200.total == 2
