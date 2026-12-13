import pytest

from tdoc.config import InputError
from tdoc.indexer import index_folder
from tdoc.llm import FakeLLM
from tdoc.qa import NOT_FOUND_ANSWER, ROUTE_AUTO, ROUTE_ESCALATE, SYSTEM_PROMPT, answer_question
from tdoc.schema import Hit


def _hit(rank: int = 1, score: float = 0.8, source: str = "password-policy.md", text: str = "비밀번호는 최소 12자 이상이어야 하며 90일마다 변경합니다.") -> Hit:
    return Hit(
        rank=rank,
        chunk_id=f"{source}#{rank}",
        source=source,
        section="기본 규칙",
        score=score,
        text=text,
    )


def test_empty_question_and_empty_hits_zero_llm_calls():
    llm = FakeLLM("비밀번호는 12자 이상이어야 합니다 [1].")
    with pytest.raises(InputError):
        answer_question("   ", hits=[_hit()], llm=llm)
    assert llm.call_count == 0

    res = answer_question("비밀번호 규정", hits=[], llm=llm)
    assert llm.call_count == 0
    assert res.answer == NOT_FOUND_ANSWER
    assert res.route == ROUTE_ESCALATE
    assert res.cited_sources == []
    assert res.top_score == 0.0


def test_threshold_boundary_0_329999_vs_0_33():
    # 0.329999 rounds to 0.3300 for display, but raw score is < 0.33 -> 0 LLM calls
    low_llm = FakeLLM("비밀번호는 12자 이상이어야 합니다 [1].")
    low_res = answer_question(
        "비밀번호는 몇 자 이상이어야 하나요?",
        hits=[_hit(score=0.329999)],
        min_score=0.33,
        llm=low_llm,
    )
    assert low_llm.call_count == 0
    assert low_res.answer == NOT_FOUND_ANSWER
    assert low_res.route == ROUTE_ESCALATE
    assert low_res.cited_sources == []

    # 0.33 is >= 0.33 -> LLM called once and answer accepted
    ok_llm = FakeLLM("비밀번호는 최소 12자 이상이어야 합니다 [1].")
    ok_res = answer_question(
        "비밀번호는 몇 자 이상이어야 하나요?",
        hits=[_hit(score=0.33)],
        min_score=0.33,
        llm=ok_llm,
    )
    assert ok_llm.call_count == 1
    assert ok_res.answer == "비밀번호는 최소 12자 이상이어야 합니다 [1]."
    assert ok_res.route == ROUTE_AUTO
    assert ok_res.cited_sources == ["password-policy.md"]
    assert "3문장" in SYSTEM_PROMPT


def test_not_found_high_score_excerpts_lack_answer():
    hits = [_hit(score=0.91)]
    for draft in (
        "문서에서 찾지 못했습니다.",
        "규정에서 답을 찾지 못했습니다 [1].",
        "발췌에 해당 내용이 명시되어 있지 않습니다 [1].",
    ):
        llm = FakeLLM(draft)
        res = answer_question("점심 식대 한도는 얼마인가요?", hits=hits, llm=llm)
        assert llm.call_count == 1
        assert res.answer == NOT_FOUND_ANSWER
        assert res.route == ROUTE_ESCALATE
        assert res.cited_sources == []


def test_citations_fail_closed_and_deduplicate_sources():
    # top_k=5 requested, but only n=2 hits actually returned
    hits = [
        _hit(rank=1, score=0.85, source="password-policy.md", text="비밀번호는 최소 12자 이상이어야 합니다."),
        _hit(rank=2, score=0.75, source="remote-work-vpn.md", text="화면 보호기는 10분 이내 잠금으로 설정합니다."),
    ]

    # [0], [3] (n+1), no citation, empty answer, and mixed valid+invalid [1][3] must all be rejected
    for bad_draft in (
        "비밀번호는 최소 12자 이상이어야 합니다 [0].",
        "비밀번호는 최소 12자 이상이어야 합니다 [3].",
        "비밀번호는 최소 12자 이상이어야 합니다.",
        "   ",
        "비밀번호는 최소 12자 이상이어야 하며 [1] 화면 보호기는 10분 이내 잠금입니다 [3].",
    ):
        res = answer_question("보안 규정", top_k=5, hits=hits, llm=FakeLLM(bad_draft))
        assert res.answer == NOT_FOUND_ANSWER
        assert res.route == ROUTE_ESCALATE
        assert res.cited_sources == []

    # Duplicate valid citations preserve original [number] in answer and deduplicate cited_sources in first-citation order
    dup_draft = "화면 보호기는 10분 이내 잠금으로 설정합니다 [2]. 비밀번호는 최소 12자 이상이어야 합니다 [1][2]."
    res_ok = answer_question("보안 규정", top_k=5, hits=hits, llm=FakeLLM(dup_draft))
    assert res_ok.route == ROUTE_AUTO
    assert res_ok.answer == dup_draft
    assert res_ok.cited_sources == ["remote-work-vpn.md", "password-policy.md"]


def test_number_grounding_5_vs_25_and_question_only_numbers():
    hits = [
        _hit(rank=1, score=0.88, source="meeting-room.md", text="회의실 예약은 시작 25분 전까지 취소할 수 있습니다."),
        _hit(rank=2, score=0.72, source="software-usage.md", text="프로그램 설치 승인은 영업일 3일 이내 처리됩니다."),
    ]

    # '5' must not be justified by '25'
    res_sub = answer_question(
        "회의실 취소는 언제까지 가능한가요?",
        hits=hits,
        llm=FakeLLM("회의실 예약은 시작 5분 전까지 취소할 수 있습니다 [1]."),
    )
    assert res_sub.answer == NOT_FOUND_ANSWER
    assert res_sub.route == ROUTE_ESCALATE
    assert res_sub.cited_sources == []

    # Number present only in the question (7) or only in uncited hit [2] (3) must be rejected when citing only [1]
    res_qnum = answer_question(
        "회의실 취소는 7분 전까지 가능한가요?",
        hits=hits,
        llm=FakeLLM("회의실 예약은 시작 7분 전까지 취소할 수 있습니다 [1]."),
    )
    assert res_qnum.answer == NOT_FOUND_ANSWER
    assert res_qnum.cited_sources == []

    res_uncited_num = answer_question(
        "회의실 취소는 언제까지 가능한가요?",
        hits=hits,
        llm=FakeLLM("회의실 예약은 시작 3분 전까지 취소할 수 있습니다 [1]."),
    )
    assert res_uncited_num.answer == NOT_FOUND_ANSWER
    assert res_uncited_num.cited_sources == []


def test_lexical_overlap_0_3_boundary():
    hits = [
        _hit(
            rank=1,
            score=0.9,
            source="privacy.md",
            text="개인정보 파기 절차는 파쇄기 이용을 원칙으로 합니다.",
        )
    ]
    # 10 words of length>=2: only 2 words ('개인정보', '파기') match -> 2/10 = 0.2 < 0.3 -> reject
    low_overlap = "개인정보 파기 알파 베타 감마 델타 엡실론 제타 에타 세타 [1]"
    res_low = answer_question("개인정보 파기", hits=hits, llm=FakeLLM(low_overlap))
    assert res_low.answer == NOT_FOUND_ANSWER
    assert res_low.route == ROUTE_ESCALATE
    assert res_low.cited_sources == []

    # 10 words of length>=2: 3 words ('개인정보', '파기', '파쇄기') match -> 3/10 = 0.3 >= 0.3 -> accept
    boundary_overlap = "개인정보 파기 파쇄기 베타 감마 델타 엡실론 제타 에타 세타 [1]"
    res_ok = answer_question("개인정보 파기", hits=hits, llm=FakeLLM(boundary_overlap))
    assert res_ok.route == ROUTE_AUTO
    assert res_ok.answer == boundary_overlap
    assert res_ok.cited_sources == ["privacy.md"]


def test_end_to_end_answer_question_with_sqlite_search(root, db_dir, embedding):
    (root / "password-policy.md").write_text("## 길이\n비밀번호는 최소 12자 이상이어야 합니다.\n", encoding="utf-8")
    index_folder(root, chunking="section", embedding=embedding, db_dir=db_dir)

    llm = FakeLLM("비밀번호는 최소 12자 이상이어야 합니다 [1].")
    res = answer_question(
        "비밀번호 최소 길이는?",
        root=root,
        chunking="section",
        top_k=3,
        min_score=0.1,
        embedding=embedding,
        llm=llm,
        db_dir=db_dir,
    )
    assert res.route == ROUTE_AUTO
    assert res.cited_sources == ["password-policy.md"]
    assert llm.call_count == 1
