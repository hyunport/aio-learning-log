# 69일차 Lab 01 요청문 모음 (my-work/PROMPTS.md)

이 문서는 Lab 01 실습 진행 시 CLI 에이전트(Claude Sonnet 5.5, Gemini 4 Argon, GPT-OSS 120B)에게 전달한 프롬프트 기록입니다.

---

## 1. 예제 1 · 역할 카드 및 규칙 설계 요청문 (`agy3` · Gemini 4 Argon)

```text
당신은 수석 설계자 agy3 (Gemini 4 Argon)입니다.
작업 대상 디렉토리: /Users/k5h00/port-aio/aio-01d4-stu/Last3Mon/69

오늘 69일차 [Lab 01 예제 1: 역할 카드 설계]를 진행합니다.
1. /Users/k5h00/port-aio/aio-01d4-stu/Last3Mon/69/templates/ROLE-DESIGN-TEMPLATE.md 를 읽고,
2. AGENTS.md 및 LAB-01-Q-ROLE-CARDS.md, Lecture/69/01-STAGE1-ROLE-SEPARATION.md 의 내용을 반영하여
3. /Users/k5h00/port-aio/aio-01d4-stu/Last3Mon/69/my-work/DESIGN.md 파일을 작성해 주세요.

작성 필수 항목:
- 1. 역할 카드 표 (작성자 / 검토자 / 정리자: 하는 일, 받는 것, 내놓는 것, 하지 않는 일, 테스트, LLM 필요 여부)
- 2. 검토 규칙 표 (missing_fact, personal_info, too_long, unsupported_claim 규칙 및 Code/LLM 분담)
- 이름과 사용한 에이전트(agy) 명시

완료 후 변경 사항과 작성 내용을 간결하게 보고해 주세요.
```

---

## 2. 예제 2 · 작성자 워크플로우 제작 요청문 (`agy1` · Claude Sonnet 5.5)

```text
당신은 핵심 개발자 agy1 (Claude Sonnet 5.5)입니다.
작업 대상 디렉토리: /Users/k5h00/port-aio/aio-01d4-stu/Last3Mon/69

오늘 69일차 [Lab 01 예제 2 · 작성자 워크플로우 제작]을 진행합니다.
AGENTS.md 및 LAB-01-Q-ROLE-CARDS.md 예제 2 요구사항을 정확히 준수하여 워크플로우를 작성해 주세요.

[요구사항]
1. 워크플로우 파일: /Users/k5h00/port-aio/aio-01d4-stu/Last3Mon/69/my-work/writer.json
2. 웹훅 경로: POST my-writer (responseMode: responseNode)
3. 입력 계약:
   - $json.body.facts 필수 (비어있으면 Respond to Webhook 노드로 HTTP 400, {"error": "facts are required"} 반환)
   - $json.body.request (공지 요청 문구)
   - 고쳐 쓸 때(Lab 02 대비): $json.body.previous_draft, $json.body.feedback 지원
4. LLM Agent:
   - Agent 노드(@n8n/n8n-nodes-langchain.agent, typeVersion: 3.1)
   - OpenAI chat model(@n8n/n8n-nodes-langchain.lmChatOpenAi, typeVersion: 1.2, model: "gpt-4.1-mini", credential id: "openAiCourse0001", name: "OpenAI (.env)")
   - 시스템 프롬프트: 사실(facts)만을 기반으로 간결한 IT 공지 초안 작성. 첫 줄에 [공지 제목] 포함. 날짜와 시간은 원문 형태 그대로 유지. 사실에 없는 약속·쿠폰·연락처 추가 금지. 검토나 부연 설명 없이 공지문 텍스트만 출력.
5. 결과 반환:
   - Respond to Webhook 노드로 {"draft": $json.output 또는 정제된 텍스트} 반환
6. 필수 절차:
   - AGENTS.md 1절에 따라 워크플로우의 입력 · 노드 순서 · 결과 모양을 3~5줄로 정리
   - my-work/writer.json 작성
   - uv run tools/flow.py check my-work/writer.json 실행하여 오류 0건 통과 확인

완료 후 변경 노드와 check 결과를 보고해 주세요.
```

---

## 3. 과제 · 검토자 워크플로우 제작 요청문 (`agy1` · Claude Sonnet 5.5)

```text
당신은 핵심 개발자 agy1 (Claude Sonnet 5.5)입니다.
작업 대상 디렉토리: /Users/k5h00/port-aio/aio-01d4-stu/Last3Mon/69

작성자(writer) 검증이 15/15 전체 통과되었습니다!
이어서 69일차 [Lab 01 과제 · 검토자 워크플로우 제작]을 진행합니다.
AGENTS.md 및 LAB-01-Q-ROLE-CARDS.md 과제 요구사항을 준수하여 작성해 주세요.

[요구사항]
1. 워크플로우 파일: /Users/k5h00/port-aio/aio-01d4-stu/Last3Mon/69/my-work/reviewer.json
   (워크플로우 이름: "69 Reviewer (my)")
2. 웹훅 경로: POST my-reviewer (responseMode: responseNode)
3. 입력 계약:
   - $json.body.facts 및 $json.body.draft 필수 (하나라도 비어있으면 HTTP 400, {"error": "facts and draft are required"} 반환)
4. 규칙 검사 (Code 노드):
   - missing_fact: facts의 날짜(월/일) 및 시간(시:분)이 draft에 누락된 경우
   - personal_info: draft에 010... 핸드폰 번호 또는 이메일 포함된 경우
   - too_long: draft 길이가 600자 초과인 경우
5. 사실에 없는 약속 검사 (Agent + OpenAI chat model):
   - Claim check agent (gpt-4.1-mini, temperature: 0, credential id: openAiCourse0001)
   - facts에 없는 보상/선물/약속/새로운 일정 등을 검출하여 {"unsupported": [...]} 반환
6. 결과 취합 (Build review Code 노드):
   - LLM 판단의 거짓 경보(사실에 있는 단어만으로 구성된 문장) 필터링
   - 규칙 검사 이슈와 합쳐서 최종 계약 반환:
     {"passed": true/false, "codes": [...], "issues": [{"code": "...", "detail": "..."}]}
7. 검증:
   - uv run tools/flow.py check my-work/reviewer.json 오류 0건 확인

완료 후 변경 노드와 check 결과를 보고해 주세요.
```


---

## 4. Lab 02 · 작성자 고쳐 쓰기 보강 요청문 (`agy1` · Claude Sonnet 5.5)

```text
Writer agent의 systemMessage에 다음 문구를 보강해 주세요:
"Fixing never means adding: when you remove a phone number or e-mail address, do not put any other number, extension or address in its place. Return only the notice text."
보강 후 `uv run tools/flow.py check my-work/writer.json` 및 `uv run tools/flow.py push my-work/writer.json` 실행해 주세요.
```

---

## 5. Lab 02 · 협업 흐름 및 Fail-Closed 설계 요청문 (`agy3` · Gemini 4 Argon)

```text
69일차 Lab 02 진행에 맞춰 my-work/DESIGN.md 의 "3. 협업 흐름 (Lab 02, mermaid)" 부분을 작성/업데이트해 주세요.
1. Mermaid 다이어그램:
   - 요청 -> Has facts? -> Write draft -> Review draft -> 통과?
   - 통과(예): 게시 가능 (rounds: 1) -> Final notice
   - 통과(아니오): Revise draft (피드백 반영) -> Review again (원본 facts) -> 통과?
   - 2차 통과(예): 수정 후 게시 가능 (rounds: 2) -> Final notice
   - 2차 통과(아니오): 담당자 확인 (published: false)
   - Final notice -> Fork(Make title & Make chat message) -> Join(Merge) -> Combine & Send
2. 핵심 질문 답변:
   - 고쳐 쓰기 1회 제한 이유 (무한 루프 및 내선번호 등 환각 방지 Fail-Safe)
   - 검토자 무응답 대응 (Fail-Closed 원칙)
   - 정리자의 하지 않는 일 (새 정보 추가 금지)
```

---

## 6. Lab 02 · 공지 팀 워크플로우 제작 및 n8n 캔버스 시각화 요청문 (`agy1` · Claude Sonnet 5.5)

```text
my-work/notice.json 워크플로우를 새로 생성합니다.
n8n 캔버스(http://localhost:5678)에서 각 구역의 역할이 한눈에 보이도록 n8n-nodes-base.stickyNote (typeVersion: 1) 4개를 배치해 주세요:
- 구역 1 Sticky Note: "🟨 구역 1: 요청 접수 & 사실 검증 (누락 시 400 반환)"
- 구역 2 Sticky Note: "🟦 구역 2: 1차 작성 & 검토 파이프라인 (my-writer -> my-reviewer)"
- 구역 3 Sticky Note: "🟧 구역 3: 1회 재작성 & 재검토 Fail-Safe (탈락 시 사람 확인)"
- 구역 4 Sticky Note: "🟩 구역 4: 정리자 Fork-Join (메일 제목 & 메신저 글 병렬 생성 후 Join)"

노드 구성 요구사항:
1. 웹훅: POST my-notice (responseMode: responseNode)
2. Has facts? : facts 비어있으면 Reject empty (HTTP 400, {"error": "facts are required"})
3. 1차 작성/검토:
   - Write draft: HTTP Request POST http://localhost:5678/webhook/my-writer
   - Review draft: HTTP Request POST http://localhost:5678/webhook/my-reviewer (facts는 최초 웹훅 body.facts 전달)
   - Passed 1st?: review.passed 여부
4. 1차 통과 시:
   - Approved 1st: Set 노드로 route: "게시 가능", published: true, rounds: 1, codes: []
5. 1차 탈락 시:
   - Revise draft: HTTP Request POST http://localhost:5678/webhook/my-writer (previous_draft, feedback 전달)
   - Review again: HTTP Request POST http://localhost:5678/webhook/my-reviewer (최초 웹훅 body.facts와 고친 draft 전달)
   - Passed 2nd?: review.passed 여부
   - 2차 통과 시: Approved 2nd (route: "수정 후 게시 가능", published: true, rounds: 2, codes: [], first_codes: [...])
   - 2차 탈락 시: Needs review (route: "담당자 확인", published: false, rounds: 2, codes: [...], first_codes: [...])
6. 과제(정리자 Fork-Join):
   - 통과한 공지(Approved 1st 및 Approved 2nd)는 Final notice 로 집결
   - Fork:
     * Make title: Agent (gpt-4.1-mini) 메일 제목 40자 이내
     * Make chat message: Agent (gpt-4.1-mini) 메신저 2줄 120자 이내, 날짜/시간 유지, 개인 연락처 배제
   - Join editors: Merge 노드 (numberInputs: 2)
   - Combine: Code 노드로 route, published, rounds, notice, codes, title, chat 취합
   - Send result: Respond to Webhook (Needs review는 정리자 없이 바로 Send result로 연결)
```


---

## 7. Lab 03 · 협업 감사 기록(steps) 추가 요청문

```text
my-work/notice.json 의 결과 생성 노드들에 감사 기록(steps)을 추가해 주세요:
1. Approved 1st: steps = ["writer", "reviewer"]
2. Approved 2nd: steps = ["writer", "reviewer", "writer", "reviewer"]
3. Needs review: steps = ["writer", "reviewer", "writer", "reviewer"]
4. Combine 노드: out.steps = f.steps 추가
```

---

## 8. Lab 03 · 검토자 결근 대응(Fail-Closed 안전장치) 요청문

```text
my-work/notice.json 에 검토자가 다운되었을 때의 안전장치를 달아 주세요:
1. Review draft 뒤에 Reviewed? (If 노드) 배치: typeof $json.passed === 'boolean' 검사
2. 검토자 미응답(False 분기) 시 Review unavailable (Set 노드)로 연결:
   - route: "담당자 확인"
   - published: false
   - reason: "검토자가 응답하지 않아 게시하지 않습니다."
   - notice: 1차 초안 보존
   - codes: []
   - steps: ["writer", "reviewer"]
   - Send result로 바로 연결
```

---

## 9. Lab 03 과제 · 공백 검사 보완 및 어려운 테스트 검증

```text
1. Has facts? If 노드의 조건을 String($json.body.facts ?? '').trim() notEmpty 로 보완하여 공백 문자열("   ") 차단
2. cases/my-cases.json 5개 어려운 케이스 작성 및 my-notice 3회 반복 검증 (15/15 통과)
3. reference/lab03-single-agent.json 배포 후 동일 케이스 비교 테스트 (9/15 통과, 자가 검열 결함 확인)
4. 단일 에이전트 결과를 my-reviewer로 직접 검증하여 personal_info 적발 확인
```
