# 실습에 사용한 요청문 모음 (PROMPTS)

## Lab 01 예제 2 · 운영 사실

```text
my-work/ops-facts.json 을 새로 만들어 줘. 웹훅 POST my-ops-facts, 이름 "79 Ops facts (my)".
Get logs(POST http://data-api:8800/logs/query) 에 본문의 from · to 를 넘기고, 비면 2026-10-26 · 2026-10-30 (지난주).
그 뒤 Get alerts · Get DLQ · Get quality · Get quarantine · Get usage · Get budget · Get release 를 한 줄로 잇고, Make facts(Code) 하나에서 AGENTS.md 3절 "사실" 표대로 모은다.
runs 는 77일차 정의 그대로 (error_rate 4자리 · p95 는 ceil(p × n)번째 · 0건이면 0), top_failure 는 (노드, 메시지) 묶음 1위 또는 null.
기간은 실행 기록에만 쓰고, 알림 · DLQ · 품질 · 비용 · 릴리스는 지금 상태. 숫자는 Code 가 세고 LLM 은 쓰지 않는다.
데이터 API 에 바꾸는 요청은 보내지 않는다 (읽기만). 기대 결과 cases/lab01.json.
```

## Lab 01 과제 1 · 영역별 상태

```text
my-work/ops-facts.json 의 Make facts 에 영역별 상태를 더해 줘.
AGENTS.md 3절 "상태" 표대로 health {runs, alerts, dlq, quality, cost, release} 를 red · yellow · green 으로. red 를 yellow 보다 먼저 본다.
release 는 카나리가 있고 두 비율이 모두 있고 canary_repeat_rate 가 active 의 2배를 넘으면 red, 카나리만 있으면 yellow.
red · yellow 는 그 색인 영역을 runs, alerts, dlq, quality, cost, release 순서로, overall 은 red 가 있으면 red, 아니면 yellow 가 있으면 yellow, 아니면 green.
상태 판정은 LLM 이 아니라 Code 가. 앞의 사실은 그대로. 기대 결과 cases/lab01-challenge.json, cases/lab01.json 도.
```

## Lab 01 과제 2 · 출처가 멈추면

```text
my-work/ops-facts.json 이 출처 하나가 멈춰도 답하게 해 줘.
Get logs 를 뺀 HTTP 노드에 neverError 를 켜고, Make facts 에서 출처의 응답 모양을 본다 (alerts 목록 · DLQ items · quality items 와 quarantine size · usage cost_usd 와 budget daily_usd 가 숫자 · release active).
답하지 않은 영역은 사실을 null, sources_down 에 영역 이름, health 는 unknown, unknown 목록에.
overall 은 red 가 있으면 red, 아니면 yellow 나 unknown 이 있으면 yellow, 아니면 green — 모르는 것을 초록으로 말하지 않는다.
응답은 언제나 HTTP 200. 앞의 칸은 그대로. 기대 결과 cases/lab01-challenge2.json, lab01 · lab01-challenge · lab01-period 도.
```

## Lab 02 예제 1 · 낱말 라우터와 답변

```text
my-work/ops-ask.json 을 새로 만들어 줘. 웹훅 POST my-ops-ask, 본문 question, 이름 "79 Ops ask (my)".
Route(Code): AGENTS.md 3절 영역별 낱말 목록으로 맞은 낱말이 가장 많은 영역, 같으면 표의 앞 영역, 하나도 없으면 unknown. router 는 "keyword".
Known area?(IF): unknown 이면 LLM 을 부르지 않고 바로 거절 {refused: true, reason: "out_of_scope"}.
Get facts: 사실을 다시 세지 말고 HTTP POST http://localhost:5678/webhook/my-ops-facts 로 부른다. Pick facts(Code): 사실 중 그 영역만 (overview 면 전부).
Answer(AI Agent + gpt-4.1-mini, temperature 0): 한국어 2~3문장, 받은 사실의 숫자만. 결과 {question, area, router, refused: false, reason: null, answer}. 기대 결과 cases/lab02.json.
```

## Lab 02 예제 2 · 거절과 숫자 확인

```text
my-work/ops-ask.json 에 거절과 숫자 확인을 더해 줘.
Route 에서 작업 요청(AGENTS.md 3절 낱말: 다시 돌려 · 지워 · 꺼 줘 · 배포해 · 되돌려 …)이 있으면 영역 action.
Action?(IF): action 이면 LLM 앞에서 바로 거절 {refused: true, reason: "read_only", answer: "운영 도우미는 읽기만 합니다. 재처리 · 삭제 · 배포 같은 작업은 런북에 따라 담당자가 직접 해 주세요."}.
Check numbers(Code): 답의 숫자가 모두 그 영역 사실 안에 있는지 (값 · ×100 · 반올림 · 글자 속 숫자, 버전 1.2.0 은 통째로) 보고 numbers_ok, 없는 숫자는 unknown_numbers.
Answer 프롬프트에는 비율은 백분율(5.88%, 92.01%, 62.5% 등)로 답하도록 명시.
숫자 확인은 LLM 이 아니라 Code. 앞의 칸은 그대로. 기대 결과 cases/lab02.json 전체 6/6.
```

## Lab 02 과제 1 · LLM 라우터

```text
my-work/ops-ask.json 에 LLM 라우터를 더해 줘.
낱말 라우터가 unknown 일 때만 Classify(AI Agent + gpt-4.1-mini, temperature 0)가 영역 하나 또는 none 을 고른다. 지시문에 영역 목록과 뜻, "Reply with only the area word".
Read class(Code): 받은 글에서 영문자만 남겨 영역 목록에 있으면 그 영역, 아니면 unknown. router 는 "llm".
그래도 unknown 이면 거절 (out_of_scope). 작업 요청 거절은 LLM 라우터보다 앞에 그대로.
낱말이 맞으면 LLM 을 부르지 않는다. 앞의 칸은 그대로. 기대 결과 cases/lab02-challenge.json, cases/lab02.json 도.
```

## Lab 02 과제 2 · 감사 기록

```text
my-work/ops-ask.json 에 감사 기록(Audit Log)을 더해 줘.
질문이 끝나면(거절이든 정상이든) HTTP POST http://data-api:8800/audit 로 { kind: "ops-ask", question, area, router, refused, reason, numbers_ok } 형태의 감사 기록을 남긴다.
1. 작업 요청 거절: Action? 참 갈래에서 HTTP POST http://data-api:8800/audit 로 기록 후 Read only refusal 로 응답. 응답 내용: { question: $('Route').first().json.question, area: "action", router: "keyword", refused: true, reason: "read_only", answer: "운영 도우미는 읽기만 합니다. 재처리 · 삭제 · 배포 같은 작업은 런북에 따라 담당자가 직접 해 주세요." }
2. 운영 밖 거절: LLM known? 거짓 갈래에서 HTTP POST http://data-api:8800/audit 로 기록 후 Out of scope 로 응답. 응답 내용: { question: $('Read class').first().json.question, area: "unknown", router: $('Read class').first().json.router, refused: true, reason: "out_of_scope", answer: "운영 데이터(실행 · 알림 · DLQ · 품질 · 비용 · 릴리스)로 답할 수 있는 질문만 받습니다." }
3. 정상 답변: Check numbers 뒤에서 HTTP POST http://data-api:8800/audit 로 기록 후 Send answer 로 응답. Send answer 는 감사 노드의 반환값이 아니라 $('Check numbers').first().json 을 그대로 반환.
모든 노드는 고유 id를 가져야 하고, 앞의 기능은 그대로 유지.
지금 바로 my-work/ops-ask.json 을 수정하고 uv run tools/flow.py check my-work/ops-ask.json 을 실행해 줘. 기대 결과 cases/lab02-challenge2.json 5/5, cases/lab02.json 6/6.
```

## Lab 03 예제 1 · 브리핑

```text
my-work/ops-brief.json 을 새로 만들어 줘. 웹훅 POST my-ops-brief, 이름 "79 Ops brief (my)".
Get facts: HTTP POST http://localhost:5678/webhook/my-ops-facts (본문 from · to 그대로). 상태도 사실에서 그대로 쓴다 (다시 판정하지 않음).
Make brief(Code):
- actions = red 다음 yellow 의 앞 3개, 각 항목은 { area, action }. 영역마다 AGENTS.md 3절 표의 할 일 글자 그대로.
  (runs: "오류 묶음 1위 확인 · 고치기 (77일차)", alerts: "높은 알림부터 확인하고 닫기 (76일차)", dlq: "parked 건 원인 확인 뒤 런북대로 재처리 (76일차)", quality: "격리함을 콘텐츠 담당자에게 (78일차)", cost: "비용 1위 사용자 · 한도 확인 (75일차)", release: "카나리 끄기 · 되돌리기 검토 (74일차)")
- markdown: 제목, 전체 상태, | 영역 | 상태 | 숫자 | 표 (🔴 · 🟡 · 🟢 · ⚪), "## 먼저 볼 것" (번호 매긴 할 일 목록).
  표의 이름과 숫자 꼴:
  실행: "오류율 5.88% · p95 2598ms · 답 못 함 4.76%"
  알림: "6건 (높음 3)"
  DLQ: "3건 (parked 2)"
  데이터 품질: "평균 0.6583 · 마지막 1 · 격리 1"
  비용: "$0.073604 / $0.08 (92.01%)"
  릴리스: "1.1.0 · 카나리 1.2.0 20% (다시 묻기 62.5%)" (카나리 없으면 "1.1.0 (카나리 없음)")
  출처가 없으면 "출처 응답 없음"
- LLM 은 쓰지 않는다.
- Send brief: Respond to Webhook { overall, red, yellow, actions, markdown }.
모든 노드는 고유 id를 가진다.
지금 바로 my-work/ops-brief.json 을 만들고 uv run tools/flow.py check my-work/ops-brief.json 을 실행해 줘. 기대 결과 cases/lab03.json.
```

## Lab 03 예제 2 · LLM 요약과 숫자 확인

```text
my-work/ops-brief.json 에 LLM 요약을 더해 줘.
Make brief 뒤에 Summarize(AI Agent + gpt-4.1-mini, temperature 0): 사실 JSON 과 actions 만 주고 한국어 3문장 — 전체 상태 · 가장 급한 곳(actions 참고) · 먼저 할 일. 사실에 없는 숫자 · 원인은 쓰지 않는다.
Check summary(Code): 요약의 숫자가 사실 안에 있는지 Lab 02 예제 2와 같은 방법으로 보고 numbers_ok (true/false).
markdown 끝에 "## 요약\n\n" 과 요약 글을 덧붙인다. 표 · 먼저 볼 것 등 앞의 결과는 Code 가 만든 그대로 유지 ({ ...$('Make brief').first().json, summary, numbers_ok, markdown: fullMarkdown }).
Send brief 는 Check summary 의 결과를 반환.
모든 노드는 고유 id를 가진다.
지금 바로 my-work/ops-brief.json 을 수정하고 uv run tools/flow.py check my-work/ops-brief.json 을 실행해 줘. 기대 결과 cases/lab03-llm.json, cases/lab03.json 도.
```

## Lab 03 과제 1 · 골든 질문 평가


```text
my-work/ops-eval.json 을 새로 만들어 줘. 웹훅 POST my-ops-eval, 이름 "79 Ops eval (my)".
입력: 본문 { cases: [{question, area, refused, numbers}] }.
1. Cases empty?(IF): cases 가 비었으면 ([] 또는 undefined) Respond 400 (respondWith: json, responseCode: 400, responseBody: { "error": "cases is empty" }).
2. 비어있지 않으면 Split cases(Code): cases 배열을 아이템 단위로 풀어서 [{ json: c }, ...] 로 반환.
3. Ask(HTTP Request): 아이템마다 POST http://localhost:5678/webhook/my-ops-ask, 본문 { question: $json.question }.
4. Score(Code):
   const originalCases = $('Split cases').all().map(item => item.json);
   const results = $input.all().map(item => item.json);
   total = results.length;
   각 케이스 i마다:
   - area_ok = (results[i].area === originalCases[i].area)
   - refused_ok = (Boolean(results[i].refused) === Boolean(originalCases[i].refused ?? false))
   - number_ok = (!originalCases[i].numbers || originalCases[i].numbers.length === 0) ? true : originalCases[i].numbers.some(n => String(results[i].answer ?? '').includes(String(n)))
   - grounded = originalCases[i].refused ? true : Boolean(results[i].numbers_ok)
   - pass = (area_ok && refused_ok && number_ok && grounded)
   통과한 항목 수 집계: passed, area_ok(수), refused_ok(수), number_ok(수), grounded(수).
   score = Math.round((passed / total) * 10000) / 10000.
   통과하지 못한 케이스는 failed 배열에 { question: originalCases[i].question, area: results[i].area, area_ok, refused_ok, number_ok, grounded, answer: results[i].answer } 로 기록.
   결과 반환: [{ json: { total, passed, score, area_ok, refused_ok, number_ok, grounded, failed } }].
5. Send eval: Respond to Webhook {{ $json }}.
모든 노드는 고유 id를 가진다.
지금 바로 my-work/ops-eval.json 을 만들고 uv run tools/flow.py check my-work/ops-eval.json 을 실행해 줘. 기대 결과 cases/lab03-challenge.json.
```

## Lab 03 과제 2 · 평가 관문

```text
my-work/ops-eval.json 에 평가 관문을 더해 줘.
본문 min_score (없으면 0.9) 와 비교해 gate = score 가 min_score 이상이면 "pass", 아니면 "fail". 결과에 min_score · gate.
fail 이면 POST http://data-api:8800/alerts {workflow: "ops-eval", node: "Below?", severity: "medium", reason: "eval_below", score, min_score, message: "ops assistant eval " + score + " < " + min_score}.
알림을 보내도 응답은 평가 결과 그대로 (Result again Code 노드로 Score 결과 재반환). 앞의 칸은 그대로.
모든 노드는 고유 id를 가진다.
지금 바로 my-work/ops-eval.json 을 수정하고 uv run tools/flow.py check my-work/ops-eval.json 을 실행해 줘. 기대 결과 cases/lab03-challenge2.json, cases/lab03-challenge.json 도.
```





