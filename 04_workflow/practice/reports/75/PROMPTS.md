# Lab 01 예제 2 · 비용 계산 요청문

my-work/cost.json (baseline을 복사한 것)의 웹훅 경로를 `my-cost`로, 이름을 "75 IT helpdesk (my)"로 바꿔 줘.
Has question? 뒤에 Get prices(HTTP GET `http://data-api:8800/prices`)를 넣어 줘.
Build result에서 단계마다 `cost_usd = (prompt_tokens × input + completion_tokens × output) ÷ 1,000,000`을
그 단계 model의 단가로 계산해 `usage.by_step.<단계>.cost_usd`에, 합을 `cost_usd`에 넣어 줘. 소수 8자리에서 반올림.
기대 결과 `cases/lab01.json`.

## Lab 03 예제 1 · 하루 예산

my-work/cost.json의 Get ticket 뒤에 Within budget?(If)을 넣어 Get budget의 `over`가 false일 때만 Rule classify로, 넘었으면 Over budget(Code) → Send over budget으로 보낸다.
Over budget은 LLM 없이 접수 건이 있으면 그 상태·메모를, FAQ가 있으면 첫 FAQ의 `answer` 원문에 "(오늘 자동 답변 한도를 넘어 FAQ 원문으로 안내합니다.)"를 붙인다.
결과는 `route: 한도 초과`, `llm_calls: 0`, `cost_usd: 0`, `usage`의 토큰도 0으로 한다.
기대 결과 `cases/lab03.json`.

## Lab 03 예제 2 · 사용자별 1분 한도

my-work/cost.json의 Get budget 바로 뒤에 Recent requests(HTTP GET `http://data-api:8800/usage/user/<user>?window=60`)를 넣는다.
Under user limit?(If)에서 `count`가 Get budget의 `user_limit_per_min`보다 작으면 Get prices로, 아니면 Too many(Respond, HTTP 429)로 보낸다.
Too many의 본문은 `{route: '잠시 후', answer, retry_after: 60, llm_calls: 0, cost_usd: 0}`이다. 이 갈래에서는 FAQ·접수 조회도 하지 않는다.
기대 결과 `cases/lab03-limit.json`, `cases/lab03.json`, `cases/lab02-challenge.json`.

## Lab 03 과제 1 · 비용 보고서

`my-work/cost-report.json`에 새 워크플로우를 만든다. `my-cost-report` 웹훅에서 Get summary(GET `/usage/summary`) → Get budget(GET `/budget`) → Make report(Code) → Send report로 보낸다.
`avg_usd = cost_usd ÷ requests`이고, `projected_month_usd = avg_usd × requests_per_day × workdays`이다. `workdays` 기본값은 22, `requests_per_day`가 없으면 현재 요청 수이다.
`top_user`는 `by_user`에서 비용이 가장 큰 사람이고, `by_model`은 모델마다 비용이다. 금액은 최종 계산 후 소수 6자리로 반올림한다. LLM은 쓰지 않는다.
기대 결과 `cases/lab03-challenge.json`.

## Lab 03 과제 2 · 모델 변경 가정

`my-work/cost-report.json`의 Get budget 뒤에 Get prices(GET `/prices`)를 넣는다.
본문에 `what_if_model`이 있으면 모든 호출의 입력·출력 토큰 합을 해당 모델의 `input`·`output` 단가로 재계산하고 `what_if: {model, cost_usd, saving_usd, projected_month_usd}`를 더한다. `saving_usd = 현재 cost_usd − what_if.cost_usd`이다.
단가표에 없는 모델은 Known model?(If)에서 갈라 HTTP 400 `{error: 'unknown model', model, known}`으로 응답한다. `what_if_model`이 없으면 과제 1 결과와 같다.
기대 결과 `cases/lab03-challenge2.json`, `cases/lab03-challenge.json`.
