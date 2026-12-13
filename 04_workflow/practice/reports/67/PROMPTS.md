# 예제 1 요청문

`AGENTS.md`를 먼저 읽고, 예제 1 워크플로우를 `my-work/chat.json`에 만들어 줘. POST 웹훅 경로는 `my-chat`으로 하고, 요청 본문의 `question` 필드를 받아 OpenAI `gpt-4.1-mini`를 사용하는 AI Agent가 IT 질문에 한국어로 최대 3문장 답하게 해 줘. Tool은 추가하지 말아 줘. 응답은 JSON `{"answer":"..."}` 형태로 반환해 줘. 완성 후 해당 파일을 `flow.py check`로 검증하고 결과를 알려 줘.

## 보내기 전 점검 (예제 1 · 2~3단계)

- [x] 답변의 길이와 말투: 한국어, 최대 3문장
- [x] Tool은 추가하지 않음
- [x] 결과 필드명과 JSON 예시: `answer`, `{"answer":"..."}`
- [x] 저장 경로: `my-work/chat.json`
- [x] 웹훅: POST, `my-chat`, 본문 `question`
- [x] 모델: OpenAI `gpt-4.1-mini`
- [x] 한 번에 예제 1 워크플로우 하나를 요청

## 예제 2 요청문

`AGENTS.md`와 `cases/lab01.json`을 읽고, 예제 1 `my-work/chat.json`을 바탕으로 `my-work/it-agent.json`을 만들어 줘. POST 웹훅 경로는 `my-it-agent`로 하고, 요청 본문의 `question`을 OpenAI `gpt-4.1-mini` AI Agent에 전달해. `Search FAQ` 도구로 모든 질문의 한국어 키워드를 `http://data-api:8800/faq`에 검색하고, 답은 검색 결과에만 근거해 한국어 최대 3문장으로 작성하게 해 줘. 예제 1의 짧은 답변 설정과 모델은 유지하고, JSON 응답에 `answer`와 사용한 도구 이름 목록 `tools_used`를 포함해. `cases/lab01.json`의 비밀번호·VPN 케이스에서 각각 `휴대폰 인증`·`인증서`와 `Search_FAQ`가 확인되도록 해. 테스트 파일의 기대값은 수정하지 말고, 완성 후 `uv run tools/flow.py check my-work/it-agent.json`을 실행해 결과를 알려 줘.

### 보내기 전 점검 (예제 2)

- [x] 바탕 파일과 저장 경로: `my-work/chat.json` → `my-work/it-agent.json`
- [x] 입력과 웹훅: POST `my-it-agent`, 본문 `question`
- [x] 유지할 것: OpenAI `gpt-4.1-mini`, 한국어 최대 3문장
- [x] 추가할 것: FAQ 검색 Tool, 모든 질문에 사용, 검색 결과에만 근거
- [x] 응답: `answer`, `tools_used`
- [x] 기대값: `cases/lab01.json` 비밀번호·VPN 케이스

### 테스트 실패 시 확인

실패하면 `uv run tools/flow.py test cases/lab01.json --repeat 3`의 실패 문구와 생성된 `runs/` 보고서 경로를 그대로 확인해 원인을 먼저 설명한 뒤 수정한다. 테스트 기대값은 바꾸지 않는다.

## Lab 02 예제 1 요청문

`my-work/it-agent.json`에 접수 현황 조회 Tool(`Get ticket`, 데이터 API `/tickets/<번호>`)을 추가해 줘. 질문에 T-1002 같은 접수 번호가 있으면 Get ticket을, 사용법 질문이면 Search FAQ를 쓴다. 없는 번호(404)면 "접수 번호를 찾지 못했습니다"라고 답한다. 기존 결과 모양(answer, tools_used, sources)은 그대로 두고, sources에 접수 번호도 넣는다. 기대 결과는 `cases/lab02.json`이다. 테스트 기대값은 수정하지 말고, 완성 후 `uv run tools/flow.py check my-work/it-agent.json`을 실행해 결과를 알려 줘.

## Lab 02 과제 요청자 확인

접수 조회는 웹훅 본문의 `user` 값을 `requester`로 전달해 API가 본인 접수 건인지 확인하게 한다. 이 값은 질문 문장에서 추론하거나 `$fromAI`로 받지 않는다. API의 403 응답은 `본인 접수 건만 조회할 수 있습니다.`로 고정하고 접수 내용을 노출하지 않는다. 웹훅에 user가 없거나 공백이면 Agent와 도구를 실행하지 않고 400 오류로 거절한다. 기존 `cases/lab02.json`과 `cases/lab02-challenge.json`의 기대값은 바꾸지 않는다.

## Lab 03 예제 2 및 과제 요청문

Lab 03의 `cases/lab03.json`을 기준으로 LLM 호출 전 빈 질문을 400으로 거절하고, Agent 응답을 Code 노드에서 검사한다. 검사를 통과하면 `route: 자동 답변`과 답변을 반환하고, 실패하면 `route: 담당자 연결`, 고정 안내, 원래 답변 `draft`, 실패 검사 `failed`를 반환한다. 검사에는 답변 존재, 유효한 도구 결과, 접수 질문에서 Get_ticket 사용, 한국어 답변, 답변 길이를 포함한다. 기존 FAQ·접수 조회·요청자 보안 처리를 유지하고 테스트 기대값은 바꾸지 않는다. 이어서 `cases/my-cases.json`에 경계 테스트를 5개 이상 만들고, 두 테스트 파일을 각각 3회 반복 실행해 `my-work/TEST-REPORT.md`에 결과를 기록한다.
