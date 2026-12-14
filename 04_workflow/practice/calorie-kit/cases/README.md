# `cases/` 폴더 가이드 (자동화 테스트 케이스 JSON)

`uv run tools/flow.py test cases/<파일명>.json -v` 명령으로 워크플로우의 정확도를 검증하는 파일들이 위치합니다.

## 생성해야 할 파일 목록과 들어갈 내용

1. **`lab01.json`** (1단계 기본 테스트)
   - 대상 웹훅: `my-diet-kit`
   - 검증 항목:
     - `kit-cutting.json` → `status: 200`, `equals: {"kind": "cutting", "published": true, "codes": []}`, `contains: {"coaching": ["[감량 식단 코칭]", "수분 섭취"]}`
     - `kit-bulk.json` → `status: 200`, `equals: {"kind": "bulk", "published": true}`
     - `kit-keto.json` → `status: 200`, `equals: {"kind": "keto", "published": true}`
     - `kit-missing-amount.json` → `status: 200`, `equals: {"needs_check_count": 1}`
     - `kit-empty.json` → `status: 400`

2. **`lab01-challenge.json`** (1단계 심화 테스트)
   - 대상 웹훅: `my-diet-kit`
   - 검증 항목:
     - `kit-intermittent.json` (새로 추가한 간헐적 단식 모드) → `status: 200`, `equals: {"kind": "intermittent", "published": true}`
     - `kit-unknown.json` (`kind: "starving"`) → `status: 400`, 응답에 허용된 `kinds` 목록 포함 여부 확인

3. **`lab02-module.json`** (2단계 모듈 단독 테스트)
   - 대상 웹훅: `my-diet-rule-check`
   - 검증 항목: `module-good.json`, `module-over-calorie.json`, `module-extreme-fasting.json`, `module-personal-info.json`, `module-missing-phrase.json` 각각에 대해 `passed` 및 `codes` 일치 여부 확인

4. **`lab02-challenge.json`** (2단계 SMS 모듈 재사용 테스트)
   - 대상 웹훅: `my-diet-sms`
   - 검증 항목: `sms-cutting.json` 통과 여부, `sms-phone.json` 개인정보 차단 여부, `sms-empty.json` 400 에러 확인

5. **`lab03.json`** (3단계 하위 호환 v1.1 테스트)
   - 대상 웹훅: `my-diet-rule-check`, `my-diet-kit`, `my-diet-sms`
   - 검증 항목: `banned_foods`(알레르기/금지 식품) 입력 시 `banned_food` 코드 반환 여부 + 기존 키트/SMS 정상 동작 확인

6. **`lab03-v2.json`** (3단계 깨지는 변경 v2 버전 분리 테스트)
   - 대상 웹훅: `my-diet-rule-check-v2`, `my-diet-kit` (v2 사용), `my-diet-sms` (v1.1 유지)
   - 검증 항목: `over_calorie`나 `too_long` 발생 시 v2에서는 `passed: true`, `blocking: []`, `warnings: ["over_calorie"]`로 분류되는지 확인

7. **`my-cases.json`** (나만의 엣지 케이스 모음)
   - 예: 0kcal 음식이 섞인 경우, 연락처와 칼로리 초과가 동시에 발생한 경우, 영어 식단 입력 등 직접 설계한 테스트 케이스
