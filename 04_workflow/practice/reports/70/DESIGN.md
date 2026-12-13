# 재사용 설계서 · 공지 키트와 규칙 검사 모듈

- 이름: k5h00
- 사용한 CLI 에이전트: agy (agy3 / Gemini 4 Argon)
- 이 파일을 `my-work/DESIGN.md`로 복사해 채웁니다.

## 1. 복사본 비교 (Lab 01 예제 1)

| 노드 | 세 파일에서 같은가 | 다른 것 (점검 · 보안 · 교육) | 어디로 (모듈 · 설정 표 · 그대로) |
| --- | --- | --- | --- |
| `Notice webhook` | **다름** (웹훅 `path`) | • 점검: `sample-maintenance`<br/>• 보안: `sample-security`<br/>• 교육: `sample-training` | **그대로 (통합 웹훅 1개)**: `my-notice-kit` 하나로 합치고 본문 `kind` 필드로 구분 |
| `Has facts?` | **같음** | `facts`가 비어 있지 않은지 검사 (동일) | **그대로** |
| `Reject empty` | **같음** | HTTP 400 `{"error": "facts are required"}` 반환 (동일) | **그대로** |
| `Writer agent` | **다름** (`systemMessage` 내 머리말 · 필수 문장 · 작성 주의사항) | • **점검**: 머리말 `[점검 안내]`, 필수 문장 없음, 주의: 작업 중 사용 불가 항목 및 종료 후 조치 안내<br/>• **보안**: 머리말 `[보안 안내]`, 필수 문장 `IT팀은 절대 비밀번호를 묻지 않습니다.`, 주의: 해야 할 일/절대 하지 말아야 할 일 안내 및 비밀번호 요구 금지<br/>• **교육**: 머리말 `[교육 안내]`, 필수 문장 `신청은 IT 포털에서 할 수 있습니다.`, 주의: 참석 대상·일시·장소·신청 방법 안내 | **설정 표 (`Kind settings`) + 공통 지시문**: 종류별 값(`prefix`, `required_phrases`, `note`)은 **설정 표**로 빼고, 프롬프트 뼈대는 **그대로** 유지해 표를 참조 |
| `OpenAI chat model` | **같음** | `gpt-4.1-mini`, `temperature: 0`, Credential `openAiCourse0001` (동일) | **그대로** |
| `Build draft` | **같음** | LLM 출력에서 코드 블록(```` ``` ````) 제거 후 `draft` 추출 (동일) | **그대로** |
| `Rule checks` | **다름** (`max_length` · `required_phrases` 상수값만 다르고 검사 코드 로직은 같음) | • **점검**: `max_length: 600`, `required_phrases: []`<br/>• **보안**: `max_length: 500`, `required_phrases: ["IT팀은 절대 비밀번호를 묻지 않습니다."]`<br/>• **교육**: `max_length: 800`, `required_phrases: ["신청은 IT 포털에서 할 수 있습니다."]`<br/>*(날짜·시간 누락 `missing_fact`, 개인정보 `personal_info`, 길이 `too_long`, 필수 문구 `missing_phrase` 검사 로직은 동일)* | **설정 표 + 모듈**: 종류별 기준값(`max_length`, `required_phrases`)은 **설정 표**로 빼고, 공통 검사 로직은 **모듈**(Lab 02 하위 워크플로우)로 분리 |
| `Build result` | **다름** (`kind` 문자열 상수) | • 점검: `kind: 'maintenance'`<br/>• 보안: `kind: 'security'`<br/>• 교육: `kind: 'training'` | **설정 표**: 입력/설정 표의 `kind` 값을 읽도록 변경 |
| `Send result` | **같음** | 최종 JSON 응답 반환 (동일) | **그대로** |

- 보안 공지의 규칙을 하나 고쳐야 한다면, 지금은 몇 곳을 고쳐야 하나?
  - **보안 공지 자체의 규칙(예: 필수 문구 변경)을 고칠 때**: `samples/notice-security.json` 파일 안의 **`Writer agent` 지시문(`systemMessage`)과 `Rule checks` 코드(`required_phrases` 배열) 총 2곳**을 동시에 고쳐야 합니다 (게다가 코드 안에서 같은 객체 리터럴이 5번 중복 작성되어 있어 실제로는 코드 내 여러 줄을 모두 고쳐야 하는 위험이 있습니다).
  - **만약 모든 공지에 공통 규칙(예: 사외 링크 금지)을 하나 추가하거나 고쳐야 한다면**: 파일 3개(`maintenance`, `security`, `training`) × 각 파일의 2곳(`Writer agent` 지시문 + `Rule checks` 검사 코드) = **총 6곳**을 고쳐야 합니다.

## 2. 설정 표 (Lab 01 예제 2 · 과제)

| kind | 머리말 | 최대 길이 | 꼭 넣을 문장 | 주의 |
| --- | --- | --- | --- | --- |
| maintenance | `[점검 안내]` | 600 | — | 작업 중 사용 불가 항목, 종료 후 조치 안내 |
| security | `[보안 안내]` | 500 | IT팀은 절대 비밀번호를 묻지 않습니다. | 해야 할 일/절대 하지 말아야 할 일 안내, 비밀번호 요구 금지 |
| training | `[교육 안내]` | 800 | 신청은 IT 포털에서 할 수 있습니다. | 참석 대상·일시·장소·신청 방법 안내 |
| survey (새 종류) | `[설문 안내]` | 500 | 응답은 익명으로 처리됩니다. | 설문 목적, 마감일, 소요 시간 안내 |

- 새 종류를 더할 때 고친 노드: `Kind settings` (설정 표 한 곳만 한 줄 추가)
- 없는 종류를 막기 위해 추가한 노드: `Known kind?` (If 노드) 및 `Reject unknown kind` (400 응답 노드)

## 3. 모듈 계약 (Lab 02)

| 모듈 | id | 입력 (이름 · 종류) | 결과 | 쓰는 곳 |
| --- | --- | --- | --- | --- |
| 규칙 검사 | `modRuleCheck01` | • `facts` (string)<br/>• `draft` (string)<br/>• `max_length` (number)<br/>• `required_phrases` (array) | `{"passed", "codes", "issues"}` | • 공지 키트 (`my-work/notice-kit.json`)<br/>• 문자 공지 (`my-work/sms.json`)<br/>• 모듈 시험 웹훅 (`my-work/rule-check-test.json`) |

## 4. 바꿀 때 (Lab 03)

| 바꾼 것 | 하위 호환인가 | 같은 id · 새 id | 다시 돌린 테스트 | 결과 |
| --- | --- | --- | --- | --- |
| 바깥 링크 검사 (`allowed_domains`) | **예 (하위 호환)**<br/>• `allowed_domains` 미입력·빈 배열 시 기본값 `["intra.example.com"]` 적용<br/>• 기존 입력·결과 필드(`passed`, `codes`, `issues`) 유지 | **같은 id** (`modRuleCheck01`) | `cases/lab03.json`<br/>`cases/lab02-module.json`<br/>`cases/lab01.json`<br/>`cases/lab02-challenge.json` | • 변경 전: `lab03` 3/4 (`external_link` 미검출)<br/>• 변경 후: `lab03` 4/4, `lab02-module` 5/5, `lab01` 5/5, `lab02-challenge` 4/4 통과 |
| 심각도 (`blocking` · `warnings`) | **아니오 (깨지는 변경)**<br/>• `passed`의 뜻 변경 (`too_long`이어도 통과)<br/>• 결과 필드가 `blocking`/`warnings`로 분리 | **새 id** (`modRuleCheck02`)<br/>(SMS는 v1 유지, 키트만 v2로 이관) | `cases/lab03-v2.json`<br/>`cases/lab01.json`<br/>`cases/lab02-challenge.json` | • `lab03-v2` 5/5 통과<br/>• `lab01` 5/5 통과 (키트가 기존 `codes` 필드도 보존)<br/>• `lab02-challenge` 4/4 통과 (SMS 영향 없음) |

## 5. 영향 표 (Lab 03 과제)

| 모듈 · 버전 | 쓰는 워크플로우 | 그 워크플로우의 테스트 |
| --- | --- | --- |
| `modRuleCheck01` (v1.1) | • 모듈 시험용 웹훅 (`my-work/rule-check-test.json`)<br/>• 문자 공지 (`my-work/sms.json`) | `cases/lab02-module.json`<br/>`cases/lab03.json`<br/>`cases/lab02-challenge.json` |
| `modRuleCheck02` (v2) | • v2 모듈 시험용 웹훅 (`my-work/rule-check-v2-test.json`)<br/>• 공지 키트 (`my-work/notice-kit.json`) | `cases/lab03-v2.json`<br/>`cases/lab01.json`<br/>`cases/lab01-challenge.json`<br/>`cases/my-cases.json` |
