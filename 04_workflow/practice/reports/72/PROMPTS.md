# 실습 요청문 기록

## Lab 02 예제 1 · 규칙으로 분류하기

빈칸 답: ① `/T-?\d{4}/i` · ② `results.length > 0` · ③ `Parse category` · ④ `rule`.

> 아래 문장은 구현 후 수업자료의 뼈대에 맞춰 정리한 요청문입니다. 당시 별도로 에이전트에게 입력한 원문은 아닙니다.

```text
my-work/helpdesk.json 의 순서를 바꿔 줘:
Has question? → Start clock → Search FAQ → After FAQ → Get ticket → After data → Rule classify(Code) → After rule → Known?(If).

Rule classify: 질문에 T-1234 같은 번호(/T-?\d{4}/i)가 있으면 ticket,
FAQ 결과가 results.length > 0 이면 faq, 아니면 unknown.
출력은 {category, by:'rule'}로 한다.

Known? true → Answer, false → Classify → Parse category → After classify → Answer.
두 길 모두 Answer가 $json.category 로 분류를 읽을 수 있게 한다.

Build result: Parse category가 실행됐으면 그 분류를, 아니면 Rule classify의 분류를 쓴다.
steps에는 실제로 지나간 rule 또는 classify를 기록하고, llm_calls는 실제 Agent 실행 수로 센다.
기존 답·검토·faq_ms·ticket_ms·slowest_step·llm_ms·budget_ms·over_budget는 유지한다.
규칙 단계의 시간은 rule_ms로 기록한다.

cases/lab02.json의 앞 네 케이스와 기존 Lab 01 테스트를 확인한다.
```


## Lab 02 예제 2 · 같은 질문 캐시

빈칸 답: ① `trim().toLowerCase().replace(/\s+/g, ' ')` · ② `body.no_cache !== true` · ③ `neverError: true` · ④ `ticket`.

> 실제 구현에서는 접수 번호 질문도 캐시 조회 전에 건너뛰도록 `use_cache` 조건에 추가했습니다.

```text
my-work/helpdesk.json 에 질문 캐시를 더해 줘.
Start clock 다음 Cache key(Code)에서 질문을 앞뒤 공백 제거·소문자·연속 공백 하나로 정규화한다.
no_cache가 true이거나 질문에 T-1234 같은 접수 번호가 있으면 use_cache는 false다.

Use cache? true → Cache lookup(GET /cache/<encodeURIComponent(key)>, 404는 neverError로 처리)
→ Cached? value가 있으면 Cached result(route·category·answer·sources, llm_calls 0,
cached true, steps ['cache'], timings.total_ms) → Send cached.
캐시가 없거나 use_cache가 false이면 기존 Search FAQ 흐름으로 보낸다.

Build result 뒤 Cache it?은 category가 faq이고 use_cache가 true일 때만 저장한다.
Store in cache는 {value:{route,category,answer,sources},ttl:600}을 POST한다.
저장 응답 뒤에는 원래 Build result를 다시 꺼내 Send result로 보낸다.
ticket과 no_cache 요청은 캐시를 읽지도 쓰지도 않는다.

기대 결과 cases/lab02.json 전체와 기존 Lab 01 테스트.
```


## Lab 03 예제 1 · 데이터 API가 멈췄을 때

빈칸 답: ① `2000` · ② `2` · ③ `continueErrorOutput` · ④ `neverError: true`.

> 실제 구현의 Data down은 Code 노드입니다. 정해진 답과 함께 기존 결과 필드 및 경과 시간을 출력하기 위해서입니다.

```text
my-work/helpdesk.json 의 Search FAQ 와 Get ticket 에 options.timeout 2000,
노드 설정 retryOnFail true, maxTries 2, waitBetweenTries 500,
onError continueErrorOutput을 넣어 줘.

두 노드의 오류 출력(main 1번)은 Data down으로 보낸다.
Data down은 route 담당자 연결, answer "사내 데이터 시스템이 응답하지 않아 담당자에게 연결합니다.",
reason data_api_down 및 기존 helpdesk 결과 필드를 출력하고 Send data down(Respond)으로 이어 준다.
Get ticket의 404는 접수 없음이므로 neverError: true를 유지한다.
캐시 적중 시에는 FAQ를 호출하지 않는 기존 경로를 유지한다.

기대 결과 cases/lab03.json 및 cases/lab02.json 통과.
```


## Lab 03 예제 2 · LLM이 멈췄을 때

빈칸 답: ① `간단 답변` · ② `자동 답변 기능을 잠시 쓸 수 없어 FAQ 원문으로 안내합니다.` · ③ `담당자 연결` · ④ `llm_down`.

```text
my-work/helpdesk.json 의 Classify 와 Answer Agent 에 onError continueErrorOutput을 넣고,
두 노드의 오류 출력을 Simple answer(Code) → Send simple answer로 이어 줘.

Simple answer: 질문에 접수 번호가 있고 Get ticket 결과에 status가 있으면 route 간단 답변,
"<번호> 접수 건은 현재 '<status>' 상태입니다. <note>".
FAQ 결과가 있으면 route 간단 답변, 첫 FAQ answer +
"(자동 답변 기능을 잠시 쓸 수 없어 FAQ 원문으로 안내합니다.)", sources [그 id].
둘 다 아니면 route 담당자 연결.
모든 갈래에 llm_calls 0, reason llm_down을 넣고 기존 결과 필드도 유지한다.

기대 결과 cases/lab03-llm-down.json, cases/lab03.json, cases/lab02.json 통과.
```
