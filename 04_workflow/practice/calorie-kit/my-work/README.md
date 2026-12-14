# `my-work/` 폴더 가이드 (내 작업 결과물)

본격적인 개발을 시작할 때 CLI 에이전트(`agy`, `claude`, `codex`)가 생성할 파일들과 내가 작성할 설계/보고서 문서가 위치합니다.

## 이 폴더에 생성될 파일 목록

### 1. 워크플로우 JSON 파일 (에이전트가 생성)
- **`diet-kit.json`**: 다이어트 모드별(`cutting`, `bulk`, `keto`, `intermittent`) 설정 표(`Kind settings`)와 칼로리 합산(`1→N→1`) 및 코칭 생성을 수행하는 메인 워크플로우 (`POST /webhook/my-diet-kit`)
- **`diet-rule-check.json`**: 식단 및 코칭 초안의 안전 규칙을 검사하는 Sub-workflow 모듈 (`"id": "modDietRuleCheck01"`)
- **`diet-rule-check-test.json`**: `modDietRuleCheck01`을 단독으로 시험하기 위한 웹훅 워크플로우 (`POST /webhook/my-diet-rule-check`)
- **`diet-sms.json`**: 80자 이내 식단 요약 문자를 만들고 `modDietRuleCheck01`로 검사하는 워크플로우 (`POST /webhook/my-diet-sms`)
- **`diet-rule-check-v2.json`**: 경고(`warnings`)와 차단(`blocking`)을 분리한 v2 모듈 (`"id": "modDietRuleCheck02"`)
- **`diet-rule-check-v2-test.json`**: `modDietRuleCheck02` 단독 시험용 웹훅 (`POST /webhook/my-diet-rule-check-v2`)

### 2. 문서 파일 (내가 작성하거나 에이전트와 함께 정리)
- **`DESIGN.md`**: `../templates/REUSE-DESIGN-TEMPLATE.md`를 복사해 설정 표, 모듈 입출력 계약, 버전별 영향 표를 기록한 문서
- **`PROMPTS.md`**: 각 단계에서 에이전트에게 입력한 요청문(프롬프트) 모음
- **`TEST-REPORT.md`**: `../templates/TEST-REPORT-TEMPLATE.md`를 복사해 테스트 결과와 디버깅 내역을 정리한 보고서
