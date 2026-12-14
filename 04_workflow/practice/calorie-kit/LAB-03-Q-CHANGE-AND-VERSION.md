# 3단계 가이드 · 모듈 하위 호환 변경(v1.1)과 깨지는 변경(v2) 버전 관리

## 이 문서의 역할
70일차 `LAB-03-Q-CHANGE-AND-VERSION.md`에 해당하며, 공통 모듈의 규칙이 바뀔 때 기존 호출부(`diet-kit`, `diet-sms`)가 깨지지 않도록 관리하는 단계입니다.

## 개발 시 들어갈 주요 내용
1. **예제 1 (하위 호환 변경 · 같은 ID `modDietRuleCheck01` 유지)**:
   - 선택 입력 `banned_foods`(알레르기/금지 식품 배열, 기본값 `[]`)를 모듈에 추가하고, 초안이나 식단에 해당 식품이 있으면 `banned_food` 코드 추가
   - `banned_foods`를 넘기지 않는 기존 호출부(`diet-sms` 등)도 깨지지 않는지 확인 (`cases/lab03.json`)
2. **예제 2 (깨지는 변경 · 새 버전 `modDietRuleCheck02` 분리)**:
   - 칼로리 초과(`over_calorie`)나 글자 수 초과(`too_long`)는 발행을 아예 막는 `blocking` 대신 경고(`warnings`)로 분리하여 `{"passed", "blocking", "warnings", "issues"}`를 반환하는 `my-work/diet-rule-check-v2.json` (id: `modDietRuleCheck02`) 생성
   - `diet-kit.json`만 `modDietRuleCheck02`를 쓰도록 전환하고, `diet-sms.json`은 기존 `modDietRuleCheck01`을 그대로 유지 (`cases/lab03-v2.json`)
3. **과제 (내가 만든 엣지 케이스 `cases/my-cases.json` 및 영향 표 완성)**:
   - `my-work/DESIGN.md`의 버전별 영향 표와 `my-work/TEST-REPORT.md` 작성
