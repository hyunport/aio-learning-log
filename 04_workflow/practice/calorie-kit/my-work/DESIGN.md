# 재사용 설계서 · 다이어트 칼로리 계산 키트와 안전 검사 모듈

- 이름: k5h00
- 사용한 CLI 에이전트: agy / codex
- 이 파일을 `my-work/DESIGN.md`로 복사해 채웁니다.

## 1. 복사본 비교 (Lab 01 예제 1)

| 노드 | 세 파일(`cutting`·`bulk`·`keto`)에서 같은가 | 다른 것 | 어디로 (모듈 · 설정 표 · 그대로) |
| --- | --- | --- | --- |
| 웹훅 입력 확인 | 같음 (`kind`, `facts` 유무 검사 및 빈 입력 시 400 반환) | 웹훅 경로(`sample-diet-cutting` 등)만 다름 | **그대로** (`POST /webhook/my-diet-kit` + `Has kind and facts?` 노드로 통합) |
| 식단 칼로리 합산 (`1→N→1`) | 같음 (`facts`를 항목별로 분해 후 `(\d+)\s*kcal` 추출·합산 및 미정 항목 `needs_check_count` 집계) | 없음 (모든 다이어트 모드에서 계산 로직 동일) | **그대로** (`Kind settings` Code 노드 내 공통 파싱/합산 로직으로 유지) |
| 코칭 작성자 Agent | 프롬프트 구조와 OpenAI 모델(`openAiCourse0001`) 연결은 같음 | 모드별 머리말(`prefix`), 목표 최대 칼로리(`max_kcal`), 최대 글자 수(`max_length`), 필수 안내 문구(`required_phrases`) | **설정 표** (`Kind settings` 표에서 값을 꺼내 `Writer agent` 프롬프트에 주입) |
| 식단 안전 규칙 검사 | 검사 항목(`over_calorie`, `extreme_fasting`, `personal_info`, `too_long`, `missing_phrase`)과 판정 알고리즘은 같음 | 비교 기준치(`max_kcal`, `max_length`, `required_phrases`)만 모드별로 다름 | **모듈** (`modDietRuleCheck01` / `modDietRuleCheck02` Sub-workflow로 분리 후 `Execute Workflow`로 호출) |

## 2. 설정 표 (`Kind settings` · Lab 01 예제 2 & 과제)

| kind | 머리말 (`prefix`) | 목표 최대 칼로리 (`max_kcal`) | 최대 글자 수 (`max_length`) | 꼭 넣을 문장 (`required_phrases`) |
| --- | --- | --- | --- | --- |
| `cutting` | `[감량 식단 코칭]` | 1500 | 600 | `수분 섭취(물 2L)를 잊지 마세요.` |
| `bulk` | `[벌크업 식단 코칭]` | 2800 | 600 | `운동 직후 탄수화물과 단백질을 보충하세요.` |
| `keto` | `[키토제닉 코칭]` | 1800 | 500 | `당류와 정제 탄수화물 제한을 유지하세요.` |
| `intermittent` (신규) | `[16:8 단식 코칭]` | 1600 | 600 | `공복 시간에는 물과 블랙커피만 허용됩니다.` |

> **미등록 `kind` 방어 규칙**: 설정 표에 없는 `kind`(예: `starving`)가 들어오면 `Known kind?` 분기에서 `Reject unknown kind` 노드로 이동하여 HTTP `400`과 함께 허용 목록 `kinds: ["cutting", "bulk", "keto", "intermittent"]`를 반환합니다.

## 3. 모듈 계약 (Lab 02)

| 모듈 | id | 입력 (이름 · 종류) | 결과 | 쓰는 곳 |
| --- | --- | --- | --- | --- |
| 식단 안전 검사 v1 | `modDietRuleCheck01` | `facts` (`string`), `draft` (`string`), `total_kcal` (`number`), `max_kcal` (`number`), `max_length` (`number`), `required_phrases` (`array`) | `{"passed": boolean, "codes": string[], "issues": Array<{code, detail}>}` | `my-diet-rule-check` (`diet-rule-check-test.json`), `my-diet-kit` (`diet-kit.json` · Lab 02), `my-diet-sms` (`diet-sms.json`) |
| 식단 안전 검사 v1.1 (하위 호환) | `modDietRuleCheck01` | v1 입력 6종 + 선택 입력 `banned_foods` (`array`, 기본값 `[]`) | `{"passed": boolean, "codes": string[], "issues": Array<{code, detail}>}` (`banned_food` 코드 추가) | `my-diet-rule-check` (`diet-rule-check-test.json`), `my-diet-sms` (`diet-sms.json`), `my-diet-kit` (Lab 03 예제 1) |
| 식단 안전 검사 v2 (깨지는 변경) | `modDietRuleCheck02` | `facts` (`string`), `draft` (`string`), `total_kcal` (`number`), `max_kcal` (`number`), `max_length` (`number`), `required_phrases` (`array`), `banned_foods` (`array`, 기본값 `[]`) | `{"passed": boolean, "blocking": string[], "warnings": string[], "issues": Array<{code, detail}>, "version": 2}` (`over_calorie`, `too_long`은 `warnings`로 분류해 `passed: true` 유지) | `my-diet-rule-check-v2` (`diet-rule-check-v2-test.json`), `my-diet-kit` (`diet-kit.json` · Lab 03 예제 2) |

## 4. 바꿀 때 (Lab 03)

| 바꾼 것 | 하위 호환인가 | 같은 id · 새 id | 다시 돌린 테스트 | 결과 |
| --- | --- | --- | --- | --- |
| 알레르기/금지 식품 검사 (`banned_foods`) | **예 (하위 호환)** — `banned_foods`를 선택 입력(기본값 `[]`)으로 추가하고 기존 출력 모양(`passed`, `codes`, `issues`)을 그대로 유지함 | **같은 id** (`modDietRuleCheck01`) | `cases/lab03.json`, `cases/lab02-module.json`, `cases/lab02-challenge.json` | 모두 통과 (`Passed 4/4`, `Passed 5/5`, `Passed 3/3`) — `banned_foods`를 넘기지 않는 기존 `my-diet-sms`와 `my-diet-kit`도 수정 없이 정상 동작 |
| 심각도 분리 (`blocking` · `warnings`) | **아니오 (깨지는 변경)** — `codes` 배열 대신 `blocking`과 `warnings`로 반환 구조가 바뀌고, `over_calorie`·`too_long` 발생 시 `passed` 판정 기준이 `true`로 달라짐 | **새 id** (`modDietRuleCheck02`) | `cases/lab03-v2.json`, `cases/lab01.json`, `cases/lab01-challenge.json`, `cases/my-cases.json` | 모두 통과 (`Passed 5/5`, `Passed 6/6`, `Passed 5/5`, `Passed 4/4`) — `my-diet-kit`만 v2로 전환하고 `my-diet-sms`는 v1.1(`modDietRuleCheck01`)을 유지해 두 워크플로우 모두 안전하게 동작 |

## 5. 영향 표 (Lab 03 과제)

| 모듈 · 버전 | 쓰는 워크플로우 | 그 워크플로우의 테스트 |
| --- | --- | --- |
| `modDietRuleCheck01` (v1.1) | - `my-work/diet-rule-check-test.json` (`POST /webhook/my-diet-rule-check`)<br/>- `my-work/diet-sms.json` (`POST /webhook/my-diet-sms`) | - `cases/lab02-module.json` (모듈 기본 5대 규칙 검증)<br/>- `cases/lab02-challenge.json` (SMS 80자 요약 및 개인정보 차단 검증)<br/>- `cases/lab03.json` (`banned_foods` 검출 및 선택 입력 생략 하위 호환 검증)<br/>- `cases/my-cases.json` (연락처 + 칼로리 초과 동시 발생 엣지 케이스 검증) |
| `modDietRuleCheck02` (v2) | - `my-work/diet-rule-check-v2-test.json` (`POST /webhook/my-diet-rule-check-v2`)<br/>- `my-work/diet-kit.json` (`POST /webhook/my-diet-kit`) | - `cases/lab03-v2.json` (`blocking`/`warnings` 분리 및 키트 칼로리 초과 경고 게시 검증)<br/>- `cases/lab01.json` (다이어트 키트 모드별 기본 동작 및 `needs_check_count` 회귀 검증)<br/>- `cases/lab01-challenge.json` (`intermittent` 신규 모드 및 미등록 `kind` 400 방어 회귀 검증)<br/>- `cases/my-cases.json` (0kcal 음식 혼합 및 영어 식단 칼로리 합산 엣지 케이스 검증) |
