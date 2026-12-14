# 다이어트 전용 칼로리 계산 & 코칭 키트 (66+70일차 결합 프로젝트)

66일차(**식단 목록 `1 → N → 1` 분해 및 칼로리 합산**)와 70일차(**설정 표 템플릿화 + Sub-workflow 모듈화 + 버전 관리**) 수업 구조를 결합한 개인 프로젝트 폴더입니다.

```mermaid
flowchart LR
  subgraph 전["복사본 3개 (samples/)"]
    S1["감량(cutting) 워크플로우"]
    S2["벌크업(bulk) 워크플로우"]
    S3["키토(keto) 워크플로우"]
  end
  subgraph 후["통합 아키텍처 (my-work/)"]
    K["다이어트 키트<br/>my-diet-kit<br/>Kind settings + 1→N→1 합산"] --> M[["식단 안전 검사 모듈<br/>modDietRuleCheck01 · 02"]]
    SMS["식단 요약 문자<br/>my-diet-sms"] --> M
    T["모듈 시험용 웹훅<br/>my-diet-rule-check"] --> M
  end
  전 -.->|"공통 검증은 모듈로,<br/>모드별 기준치는 설정 표로"| 후
```

---

## 📂 폴더 구조 및 각 폴더에 들어가야 할 내용

```text
칼로리계산기/
├── README.md                         # 전체 프로젝트 구조 및 파일별 작성 가이드 (현재 문서)
├── AGENTS.md                         # CLI 코딩 에이전트용 계약 명세 및 n8n 노드 작성 규칙
├── CLAUDE.md                         # Claude Code 연동용 (@AGENTS.md 참조)
├── LAB-01-Q-TEMPLATE-KIT.md          # 1단계 가이드 · 모드별 설정 표(Kind settings) + 1→N→1 칼로리 합산
├── LAB-02-Q-MODULES.md               # 2단계 가이드 · 식단 안전 검사 모듈 분리 + SMS 워크플로우 연동
├── LAB-03-Q-CHANGE-AND-VERSION.md    # 3단계 가이드 · 하위 호환(v1.1) 및 깨지는 변경(v2) 버전 분리
├── tools/
│   └── flow.py                       # 워크플로우 문법 검사(check) · 배포(push) · 호출(call) · 테스트(test)
├── samples/                          # [비교용 원본] 템플릿화 전 모드별로 복사해 둔 워크플로우 3종
├── requests/                         # [입력 데이터] 웹훅 호출 및 테스트에 사용할 요청 JSON 모음
├── cases/                            # [테스트 스위트] 단계별 기대 결과(expect) 검증용 JSON 모음
├── reference/                        # [참조용] 단계별 막혔을 때 참고할 체크포인트 워크플로우 JSON
├── templates/                        # [문서 양식] 재사용 설계서 및 테스트 보고서 마크다운 템플릿
├── my-work/                          # [내 작업물] 에이전트가 생성할 워크플로우 JSON 및 설계서/프롬프트 기록
└── runs/                             # [실행 로그] flow.py test 실행 시 자동 저장되는 테스트 리포트 JSON
```

---

## 📋 디렉토리별 상세 작성 가이드

### 1. `samples/` (비교 분석용 샘플 워크플로우)
템플릿화하기 전, 다이어트 모드별로 따로 만들어 둔 3개의 n8n 워크플로우 JSON이 들어갑니다.
- `diet-cutting.json`: 체지방 감량용 (`[감량 식단 코칭]`, 최대 1500kcal, 수분 섭취 필수 문구)
- `diet-bulk.json`: 벌크업 증량용 (`[벌크업 식단 코칭]`, 최대 2800kcal, 운동 후 탄단지 보충 문구)
- `diet-keto.json`: 키토제닉용 (`[키토제닉 코칭]`, 최대 1800kcal, 당류/정제 탄수화물 제한 문구)

### 2. `requests/` (테스트 입력 데이터 JSON)
`flow.py call` 및 `flow.py test`가 웹훅으로 보낼 요청 본문(`body`) JSON 파일들이 들어갑니다.
- **키트 요청 (`kit-*.json`)**:
  - `kit-cutting.json`, `kit-bulk.json`, `kit-keto.json`: 모드별 정상 식단 기록 (`kind`, `foods[]` 또는 `facts`, `request`)
  - `kit-missing-amount.json`: 음식 분량/칼로리가 누락된 항목이 포함된 요청 (`needs_check` 확인용)
  - `kit-empty.json`, `kit-unknown.json`: 필수 입력 누락 또는 등록되지 않은 `kind`(예: `starving`) 요청 (400 에러 확인용)
- **모듈 단독 시험 요청 (`module-*.json`)**:
  - `module-good.json`: 기준 통과 식단 및 코칭 초안
  - `module-over-calorie.json`: 목표 칼로리(`max_kcal`) 초과 케이스 (`over_calorie`)
  - `module-under-minimum.json`: 기초대사량 위협 수준(1000kcal 미만) 단식 권유 케이스 (`extreme_fasting`)
  - `module-personal-info.json`: 코치 연락처/개인정보 노출 케이스 (`personal_info`)
  - `module-missing-phrase.json`: 모드별 필수 안내 문구 누락 케이스 (`missing_phrase`)
- **SMS 요약 요청 (`sms-*.json`)**:
  - `sms-cutting.json`, `sms-empty.json`, `sms-extreme.json`: 80자 이내 단문 식단 피드백 요청

### 3. `cases/` (자동화 검증 테스트 케이스 JSON)
`uv run tools/flow.py test cases/<파일명>.json -v`로 실행할 테스트 시나리오가 들어갑니다.
- `lab01.json`: `my-diet-kit` 기본 동작, 총 칼로리 합산(`total_kcal`), `needs_check_count` 검증
- `lab01-challenge.json`: 신규 다이어트 모드(예: `intermittent` 간헐적 단식) 추가 및 미등록 모드 400 응답 검증
- `lab02-module.json`: `my-diet-rule-check` 시험용 웹훅으로 안전 검사 모듈 단독 테스트
- `lab02-challenge.json`: `my-diet-sms` 워크플로우가 같은 모듈(`modDietRuleCheck01`)을 재사용하는지 테스트
- `lab03.json`: 하위 호환 변경(알레르기/금지 식품 코드 `banned_food` 추가) 테스트
- `lab03-v2.json`: 깨지는 변경(`modDietRuleCheck02`: 칼로리 소폭 초과를 `warnings`로 분리) 및 기존 SMS 호환성 동시 검증
- `my-cases.json`: 내가 직접 만든 엣지 케이스 테스트 모음

### 4. `my-work/` (실제 개발 결과물 저장소)
본격적인 개발 시 CLI 에이전트(`agy`, `claude`, `codex`)가 생성·수정할 파일들입니다.
- `diet-kit.json`: 메인 워크플로우 (`POST /webhook/my-diet-kit`)
- `diet-rule-check.json`: 식단 안전 검사 Sub-workflow 모듈 (`id: "modDietRuleCheck01"`)
- `diet-rule-check-test.json`: 모듈 단독 시험용 웹훅 (`POST /webhook/my-diet-rule-check`)
- `diet-sms.json`: 식단 한 줄 문자 워크플로우 (`POST /webhook/my-diet-sms`)
- `diet-rule-check-v2.json` & `diet-rule-check-v2-test.json`: Lab 03의 v2 모듈 (`id: "modDietRuleCheck02"`)
- `DESIGN.md`: `templates/REUSE-DESIGN-TEMPLATE.md`를 복사해 작성한 설계서
- `PROMPTS.md`: 에이전트에게 지시한 프롬프트 기록
- `TEST-REPORT.md`: `templates/TEST-REPORT-TEMPLATE.md`를 복사해 작성한 테스트 결과 보고서
