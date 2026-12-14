# 2단계 가이드 · 식단 안전 검사 모듈(`Sub-workflow`) 분리 및 SMS 재사용

## 이 문서의 역할
70일차 `LAB-02-Q-MODULES.md`에 해당하며, 여러 워크플로우에서 공통으로 사용하는 식단/코칭 규칙 검사를 Sub-workflow 모듈로 분리하는 단계입니다.

## 개발 시 들어갈 주요 내용
1. **예제 1 (식단 안전 검사 모듈 + 시험용 웹훅 구현)**:
   - `my-work/diet-rule-check.json` (id: `modDietRuleCheck01`): `Execute Workflow Trigger`로 시작해 `over_calorie`, `extreme_fasting`, `personal_info`, `too_long`, `missing_phrase`를 검사하고 `{"passed", "codes", "issues"}` 반환
   - `my-work/diet-rule-check-test.json` (`POST /webhook/my-diet-rule-check`): 모듈을 단독으로 빠르게(0.1초) 테스트하기 위한 웹훅 워크플로우
   - `cases/lab02-module.json`으로 검증
2. **예제 2 (다이어트 키트가 모듈을 호출하도록 리팩토링)**:
   - `my-work/diet-kit.json` 내부의 중복 검사 코드를 제거하고 `Execute Workflow` 노드로 `modDietRuleCheck01` 호출
   - 기존 `cases/lab01.json`과 `cases/lab01-challenge.json`이 수정 없이 그대로 통과하는지 회귀 테스트
3. **과제 (두 번째 사용처 `my-work/diet-sms.json` 구현)**:
   - 80자 이내로 오늘의 칼로리 요약 문자를 작성하고, 동일한 `modDietRuleCheck01` 모듈(`max_length: 80`, `required_phrases: []`)로 검사하는 SMS 워크플로우 작성
   - `cases/lab02-challenge.json`으로 검증
