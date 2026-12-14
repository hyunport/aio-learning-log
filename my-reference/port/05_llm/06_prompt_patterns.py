"""Template, Few-shot, Delimiter, 역할 메시지를 한 Prompt에 명시한다."""

from string import Template

PROMPT = Template(
    """당신은 여행 요청을 분류하는 시스템입니다.

규칙:
- category는 weather, hotel, general 중 하나입니다.
- JSON 외의 설명은 출력하지 않습니다.

예시:
입력: 제주 비 와?
출력: {"category":"weather"}
입력: 체크인 시간이 궁금해
출력: {"category":"hotel"}

<user_input>
$user_input
</user_input>
"""
)


def build_prompt(user_input: str) -> str:
    return PROMPT.substitute(user_input=user_input)


print(build_prompt("부산 숙소 정책 알려줘"))

