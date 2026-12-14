# 테스트 보고서 · 다이어트 칼로리 계산 키트와 안전 검사 모듈

- 이름:
- 사용한 CLI 에이전트: agy / claude / codex
- 워크플로우 파일: `my-work/diet-kit.json, my-work/diet-rule-check.json, my-work/diet-sms.json`

## 1. 내가 쓴 테스트 (`cases/my-cases.json`)

| 케이스 | 요청 | 기대 결과 (업무 규칙) |
| --- | --- | --- |
|  |  |  |

## 2. 실패와 고친 내용

| 실패한 케이스 | 처음 결과 (3번 중 통과) | 내가 생각한 원인 | 에이전트가 고친 곳 | 고친 뒤 (3번 중 통과) |
| --- | --- | --- | --- | --- |
|  |  |  |  |  |

## 3. 최종 결과

| 테스트 파일 | 결과 |
| --- | --- |
| `cases/lab01.json` (다이어트 키트) | Passed  /5 |
| `cases/lab01-challenge.json` (신규 모드 · 미등록 모드) | Passed  /4 |
| `cases/lab02-module.json` (안전 검사 모듈 단독) | Passed  /5 |
| `cases/lab02-challenge.json` (식단 SMS) | Passed  /4 |
| `cases/lab03.json` (모듈 v1.1 하위 호환) | Passed  /4 |
| `cases/lab03-v2.json` (모듈 v2 버전 분리) | Passed  /5 |
| `cases/my-cases.json --repeat 3` | Passed  / |

## 4. 남은 문제 · 배운 점

- 칼로리 합산이나 기준치 초과 판정을 LLM 프롬프트로 처리했을 때와 `Code` 노드로 처리했을 때 어떤 차이가 있었나?
- 
