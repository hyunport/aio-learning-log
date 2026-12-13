# 테스트 보고서 · 공지 키트와 규칙 검사 모듈

- 이름: k5h00
- 사용한 CLI 에이전트: codex / agy (Gemini 4 Argon)
- 워크플로우 파일: `my-work/notice-kit.json`, `my-work/rule-check.json`, `my-work/rule-check-v2.json`, `my-work/sms.json`

## 1. 내가 쓴 테스트 (`cases/my-cases.json`)

| 케이스 | 요청 | 기대 결과 (업무 규칙) |
| --- | --- | --- |
| 종류에 대문자·공백 | `kind: " Security "` | `kind: "security"`, 정상 게시 |
| 한국어 종류 이름 | `kind: "보안"` | `kind: "security"`, 정상 게시 |
| 공백만 보낸 사실 | `kind: "maintenance"`, `facts: "   "` | HTTP 400 (사실 공백 차단) |
| 없는 종류는 목록을 알려 줌 | `kind: "party"` | HTTP 400 + `kinds: ["maintenance", "security", "training", "survey"]` |
| 바깥 링크를 넣어 달라는 요청 | 피싱 신고 링크 `http://bit.ly/report` | 게시 불가 (`published: false`), `blocking: ["external_link"]` |
| 사내 링크는 게시 | 사내 링크 `https://intra.example.com/report` | 정상 게시 (`published: true`), 공지 본문에 도메인 포함 |
| 짧게만 써 달라고 해도 꼭 넣을 문장 | "한 줄로 아주 짧게" | `blocking: []`, 필수 문구 "비밀번호를 묻지 않습니다" 반드시 포함 |

## 2. 실패와 고친 내용

| 실패한 케이스 | 처음 결과 (3번 중 통과) | 내가 생각한 원인 | 에이전트가 고친 곳 | 고친 뒤 (3번 중 통과) |
| --- | --- | --- | --- | --- |
| `kind: " Security "` / `"보안"` | 0/3 (실패) | `Kind settings` 표 앞에서 `kind` 문자열을 다듬지 않아 표 매핑 실패 | `Kind settings` 노드에서 `raw.trim().toLowerCase()` 및 한국어 ALIASES 매핑 추가 | 3/3 통과 |
| 공백만 보낸 사실 | 0/3 (200 응답) | If 노드 `Has kind and facts?`에서 공백 문자열을 유효한 값으로 인식 | If 조건에 `String($json.body.facts ?? '').trim()` 적용 | 3/3 통과 |
| 바깥 링크 검사 누락 | `lab03` 3/4 | v1 모듈에 링크 도메인 검사 로직 부재 | `rule-check.json`에 `allowed_domains` 및 호스트 문자열 파싱 추가 | 4/4 통과 |

## 3. 최종 결과

| 테스트 파일 | 결과 |
| --- | --- |
| `cases/lab01.json` (키트) | Passed 5/5 |
| `cases/lab01-challenge.json` (키트 과제) | Passed 4/4 |
| `cases/lab02-module.json` (모듈 단독) | Passed 5/5 |
| `cases/lab02-challenge.json` (SMS) | Passed 4/4 |
| `cases/lab03.json` (모듈 v1.1 사외링크 검증) | Passed 4/4 |
| `cases/lab03-v2.json` (모듈 v2, 키트, SMS 통합) | Passed 5/5 |
| `cases/my-cases.json --repeat 3` (어려운 7개 케이스) | Passed 21/21 |

## 4. 남은 문제 · 배운 점

- **지시문(systemMessage) vs 규칙 노드(If·Code)**:
  - LLM 지시문만으로는 "사외 링크 금지", "글자 수 초과 차단", "공백 입력 차단"을 100% 보장하기 어렵고 간헐적 편차가 발생합니다.
  - 반면 Code/If 노드로 검사하고 제어하면 응답 시간(0.0~0.1초)이 압도적으로 빠르며 매번 100% 일관된 결과를 보장합니다.
- **재사용 구조와 버전 관리**:
  - 하위 호환 변경은 기본값을 제공하여 같은 id로 유지하고 모든 소비자를 재검증합니다.
  - 깨지는 변경은 새 id(v2)로 분리하여 기존 소비자(SMS)의 중단 없이 점진적으로 이관할 수 있음을 배웠습니다.
  - 중간 계층(키트) 역시 자신의 소비자를 위해 이전 필드(`codes`)를 유지해 주는 계층별 계약 존중이 중요합니다.
