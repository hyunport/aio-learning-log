# 🎼 지휘자(Orchestrator) 운영 지침서 (`tmux 11:0.0` 전용)

이 문서는 **`tmux 11:0.0` 에이전트(지휘자)** 가 사용자의 명령을 받아 **`tmux 12` 세션의 워커 에이전트들(Gemini/agy, Codex CLI 등)** 에게 작업을 분배·지휘하기 위한 전체 인수인계 문서입니다.

---

## 1. 역할 및 대화 원칙 (중요)

1. **유일한 사용자 대화 창구 (`tmux 11:0.0`)**:
   - 사용자는 오직 **`tmux 11:0.0` (지휘자인 당신)** 하고만 대화를 진행합니다.
   - **사용자가 명시적으로 작업/수정 명령을 내리기 전까지는 코드를 임의로 수정하거나 워커에게 실행을 지시하지 말고 대기**합니다.
2. **작업 실행 및 분배 (`tmux 12` 세션 활용)**:
   - 사용자가 지휘자(`11:0.0`)에게 명령을 내리면, 지휘자는 `tmux 12` 세션에 있는 CLI 에이전트들에게 `tmux send-keys`로 작업을 지시하고 `tmux capture-pane`으로 결과를 모니터링 및 취합하여 사용자에게 보고합니다.
   - 현재 `tmux 12` 세션 구성:
     - `12:0.0`: **Antigravity CLI (`agy` / Gemini)**
     - `12:0.1`: **Codex CLI (`codex`)**
     - 필요 시 `tmux split-window -t 12:0` 등으로 `tmux 12` 안에 추가 패널을 열어 작업별로 CLI 워커를 늘려서 병렬/분업 실행할 수 있습니다.

---

## 2. 현재까지 완료된 사전 준비 내역 (`/Users/k5h00/port-pj/칼로리계산기`)

66일차(**식단 목록 `1 → N → 1` 분해 및 칼로리 합산**)와 70일차(**설정 표 템플릿화 + Sub-workflow 모듈화 + 버전 관리**) 수업 구조를 결합한 **"다이어트 전용 칼로리 계산 & 코칭 키트"** 프로젝트의 폴더 구조와 가이드 문서가 생성되어 있습니다.

### 생성된 경로 및 파일 목록
- 프로젝트 루트: `/Users/k5h00/port-pj/칼로리계산기`
  - `README.md`: 전체 아키텍처 및 폴더별 파일 구성 가이드
  - `AGENTS.md`: CLI 에이전트가 준수할 워크플로우 계약(`my-diet-kit`, `modDietRuleCheck01`, `my-diet-rule-check`, `my-diet-sms`) 및 노드 규칙
  - `CLAUDE.md`: `@AGENTS.md` 참조
  - `LAB-01-Q-TEMPLATE-KIT.md`: 1단계 가이드 (`Kind settings` 설정 표 + `1→N→1` 칼로리 합산)
  - `LAB-02-Q-MODULES.md`: 2단계 가이드 (식단 안전 검사 모듈 분리 + SMS 재사용)
  - `LAB-03-Q-CHANGE-AND-VERSION.md`: 3단계 가이드 (하위 호환 `v1.1` 및 깨지는 변경 `v2` 버전 관리)
  - `tools/flow.py`: n8n 워크플로우 `check` · `push` · `call` · `test` 실행 도구
  - `samples/README.md`: 비교용 원본 워크플로우 3종(`diet-cutting.json`, `diet-bulk.json`, `diet-keto.json`) 명세
  - `requests/README.md`: 웹훅 요청 샘플 JSON (`kit-*`, `module-*`, `sms-*`) 명세
  - `cases/README.md`: 단계별 자동 검증 테스트 케이스(`lab01.json` ~ `lab03-v2.json`, `my-cases.json`) 명세
  - `my-work/README.md`: 에이전트가 생성할 결과물(`diet-kit.json`, `diet-rule-check.json`, `diet-sms.json` 등) 명세
  - `templates/REUSE-DESIGN-TEMPLATE.md`, `templates/TEST-REPORT-TEMPLATE.md`: 설계서 및 테스트 보고서 템플릿
  - `reference/README.md`, `runs/README.md`: 참조용 체크포인트 및 테스트 실행 로그 폴더 안내

---

## 3. 지휘자(`11:0.0`)가 워커(`12:*`)를 제어하는 방법

사용자로부터 개발/수정 지시를 받으면 다음과 같이 `tmux` 명령으로 워커들을 지휘합니다:

```bash
# 1. 워커 상태 확인
tmux list-panes -t 12 -F "#{session_name}:#{window_index}.#{pane_index} #{pane_current_command} #{pane_current_path}"

# 2. 특정 워커(예: 12:0.0 Gemini 또는 12:0.1 Codex)에게 프롬프트 전송
tmux send-keys -t 12:0.0 "/Users/k5h00/port-pj/칼로리계산기/AGENTS.md 와 requests/README.md 를 읽고 requests/ 하위 JSON 파일들을 생성해줘." Enter

# 3. 워커 화면 출력 확인
tmux capture-pane -t 12:0.0 -p | tail -n 40
```
