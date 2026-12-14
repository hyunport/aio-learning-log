# 테스트 보고서 · 다이어트 칼로리 계산 키트와 안전 검사 모듈

- 작성일: 2026-10-22
- 이름: 기록 없음
- 사용한 CLI 에이전트: Codex (보고서 작성)
- 워크플로우 파일: `my-work/diet-kit.json`, `my-work/diet-rule-check.json`, `my-work/diet-rule-check-test.json`, `my-work/diet-sms.json`, `my-work/diet-rule-check-v2.json`, `my-work/diet-rule-check-v2-test.json`
- 근거: `runs/`의 실행 결과 JSON. 최종 결과는 각 스위트의 가장 최근 기록 기준이며, 모든 실행은 케이스당 1회이다.

## 1. 내가 쓴 테스트 (`cases/my-cases.json`)

| 케이스 | 요청 | 기대 결과 (업무 규칙) | 기록된 결과 |
| --- | --- | --- | --- |
| 0kcal 음식 혼합 · 총합은 정상 | 물 0kcal, 덮밥 650kcal, 샐러드 550kcal의 벌크 식단 | `total_kcal: 1200`, 발행 | 1200kcal, `published: true` |
| 연락처와 칼로리 초과 동시 발생 | 1900kcal / 상한 1500kcal, 초안에 전화번호 | 개인정보로 차단 | `passed: false`, `personal_info` 포함 |
| 연락처와 칼로리 초과 · 두 코드 확인 | 같은 입력에서 칼로리 위반도 별도로 확인 | `over_calorie` 포함 | `codes: ["over_calorie", "personal_info"]` |
| 영어 식단의 kcal 합산 | 600 + 700 + 600kcal의 영어 식단 | `total_kcal: 1900`, 발행 | 1900kcal, `published: true` |

네 항목 모두 [실행 기록](../runs/my-cases-20261022-153150.json)에서 통과했다. 이 기록은 **4/4, 1회 실행**이며, 양식에 적힌 `--repeat 3` 실행 기록은 없다.

## 2. 실패와 고친 내용

`lab03`은 15:27 실행에서 3/4, 15:29 실행에서 3/4, 15:30 실행에서 4/4였다. 세 기록 모두 각 케이스를 한 번씩 실행했다. 변경 이력을 담은 로그는 없어, 아래의 수정 지점은 현재 파일과 응답을 대조해 확인 가능한 범위로 적었다.

| 실패한 케이스 | 처음 결과 | 원인으로 확인된 내용 | 확인 가능한 수정·변화 | 고친 뒤 |
| --- | --- | --- | --- | --- |
| `kit-cutting.json · 기존 키트 호환` | [15:27 기록](../runs/lab03-20261022-152739.json): HTTP 500, `Error in workflow` | 실행 기록에는 n8n 내부 오류의 상세 원인이 없다. 특정 노드나 배포 변경을 단정할 수 없다. | 다음 기록에서 HTTP 200으로 회복. 정확한 수정 지점은 기록되지 않았다. | [15:30 기록](../runs/lab03-20261022-153051.json): HTTP 200, 통과 1/1 |
| 같은 케이스 | [15:29 기록](../runs/lab03-20261022-152950.json): HTTP 200이지만 980kcal에 `extreme_fasting`, `published: false` | 발행 기대값과 단식 판정 기준이 충돌했다. | 현재 v1·v2 `Rule checks` 코드는 `totalKcal < 800`을 검사해 980kcal를 차단하지 않는다. 이 변경이 이루어진 정확한 시점은 기록되지 않았다. | [15:30 기록](../runs/lab03-20261022-153051.json): `published: true`, `codes: []`, 통과 1/1 |

## 3. 최종 결과

| 테스트 파일 | 최신 실행 기록 | 결과 |
| --- | --- | --- |
| `cases/lab01.json` (키트 기본 동작) | [15:22](../runs/lab01-20261022-152201.json) | **6/6 (100%)** |
| `cases/lab01-challenge.json` (신규·미등록 모드) | [15:22](../runs/lab01-challenge-20261022-152212.json) | **5/5 (100%)** |
| `cases/lab02-module.json` (v1 모듈 단독) | [15:21](../runs/lab02-module-20261022-152136.json) | **5/5 (100%)** |
| `cases/lab02-challenge.json` (SMS) | [15:22](../runs/lab02-challenge-20261022-152222.json) | **3/3 (100%)** |
| `cases/lab03.json` (v1.1 하위 호환) | [15:30](../runs/lab03-20261022-153051.json) | **4/4 (100%)** |
| `cases/lab03-v2.json` (v2 버전 분리) | [15:31](../runs/lab03-v2-20261022-153101.json) | **5/5 (100%)** |
| `cases/my-cases.json` (엣지 케이스) | [15:31](../runs/my-cases-20261022-153150.json) | **4/4 (100%)** |

최신 기록 합계는 **32/32**다. v2 기록에서는 `over_calorie`와 `too_long`이 `warnings`로 분류되어 `passed: true`였고, `personal_info`는 `blocking`에 들어가 `passed: false`였다. 키트는 1700kcal 초과 사례를 경고 코드와 함께 발행했고, SMS는 계속 v1 모듈을 사용해 전화번호 사례를 차단했다.

## 4. 남은 문제 · 배운 점

- **규칙과 구현의 불일치:** `AGENTS.md`는 1000kcal 미만을 `extreme_fasting`으로 정의하지만 현재 v1·v2 모듈은 800kcal 미만을 검사한다. 830kcal SMS와 980kcal 키트의 발행 기대값은 현재 구현에서는 통과하지만 문서 규칙대로라면 차단된다. 기준과 기대값을 하나로 정해야 한다.
- **반복 실행 근거:** 양식의 `my-cases.json --repeat 3`에 해당하는 기록은 없다. 4/4는 한 번 실행한 결과이며 안정성을 세 번 반복해 확인했다는 뜻은 아니다.
- **Code와 LLM의 역할:** 칼로리 합산, 기준 초과, 개인정보와 금지 식품 검사는 Code 노드의 수치·문자열 규칙으로 판정된다. 코칭 문장은 LLM이 작성하므로 `lab03`의 세 기록에서 문장이 달랐지만, 정상 응답의 `total_kcal`은 모두 980이었다. 수치와 차단 판정은 Code에 두는 편이 결과를 재현하기 쉽다.
