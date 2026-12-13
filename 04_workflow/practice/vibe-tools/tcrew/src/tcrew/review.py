"""검토자 응답의 첫 줄을 PASS / FIX / UNKNOWN으로 판정한다. 알 수 없으면 통과로 치지 않는다 (Fail-Closed)."""

from __future__ import annotations

import re

PASS = "PASS"
FIX = "FIX"
UNKNOWN = "UNKNOWN"

# PASS/FIX 바로 뒤에 영문자·숫자가 이어지면(PASSED, FIXME) 그 낱말이 아니다. 한글 조사(PASS입니다)는 허용.
_WORD = r"{}(?![A-Za-z0-9_])"
_PASS_RE = re.compile(r"^" + _WORD.format("PASS"), re.IGNORECASE)
_FIX_RE = re.compile(r"^" + _WORD.format("FIX"), re.IGNORECASE)
_ANY_PASS = re.compile(r"(?<![A-Za-z0-9_])PASS(?![A-Za-z0-9_])", re.IGNORECASE)
_ANY_FIX = re.compile(r"(?<![A-Za-z0-9_])FIX(?![A-Za-z0-9_])", re.IGNORECASE)


def parse_review(text: str) -> tuple[bool, str]:
    """(passed, decision)을 돌려준다.

    - 첫 번째 비어 있지 않은 줄을 본다 (앞쪽 빈 줄, 마크다운 꾸밈 `*_`#> `은 무시).
    - 첫 줄이 PASS로 시작하면 (True, "PASS"), FIX로 시작하면 (False, "FIX").
    - 빈 출력, 다른 시작, 또는 첫 줄에 PASS와 FIX가 함께 있으면 (False, "UNKNOWN").
    """
    first = ""
    for line in (text or "").splitlines():
        line = line.strip().lstrip("*_`#> \t")
        if line:
            first = line
            break
    if not first:
        return False, UNKNOWN
    if _ANY_PASS.search(first) and _ANY_FIX.search(first):
        return False, UNKNOWN
    if _PASS_RE.match(first):
        return True, PASS
    if _FIX_RE.match(first):
        return False, FIX
    return False, UNKNOWN
