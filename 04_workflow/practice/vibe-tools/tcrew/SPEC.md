# tcrew SPEC

- 작성자: k5h00
- 설계 에이전트: agy3 (Gemini 4 Argon)
- 대상 프로젝트: `~/vibe/tcrew` (터미널 기반 LLM 역할 협업 TUI 도구)

---

## 1. 요구 (확인할 수 있게)

| 번호 | 요구 | 요청서의 어느 말 | 확인 방법 (파일 · 숫자 · 화면) |
| --- | --- | --- | --- |
| **R1** | 역할 목록(이름, 지시문, 입력 소스)을 `crew.yaml`에 정의하고, 그 순서대로 LLM을 호출하며 앞 역할의 출력이 다음 역할의 입력으로 전달된다. | ① "공지 팀처럼 쓰는 사람, 보는 사람, 다듬는 사람이 차례로 일했으면 해요. 앞사람이 쓴 걸 다음 사람이 받아서요." | `uv run tcrew "질문" --plain` 실행 시 `writer` → `reviewer` → `editor` 순으로 출력 확인, `FakeProvider` 단위 테스트에서 호출 순서 및 `editor` 입력에 `writer` 답이 포함되는지 검증 |
| **R2** | 각 역할이 작성한 결과와 소요 시간을 역할별 **탭(Tab)**으로 분리하여 TUI 화면에 표시한다. | ② "각 역할이 무엇을 썼는지 따로따로, 그리고 얼마나 걸렸는지 보고 싶어요. 한 화면에 다 섞여 나오면 누가 뭘 했는지 모르겠더라고요." | Textual TUI 상단 탭 제목에 `<역할명> ✔/✘ <소요초>s` (예: `writer ✔ 1.2s`, `reviewer ✘ 0.9s`) 표시 및 탭 전환 시 해당 역할의 출력 본문 확인 |
| **R3** | 검토자(`reviewer`)가 수정 필요(`FIX`) 판정을 내리면 작성자(`writer`)가 **최대 1회(`max_revisions: 1`)** 고쳐 쓰고 재검토한다. 2차 검토도 실패하면 멈추고 표시하며, 검토 응답 형식을 파싱할 수 없으면 통과로 처리하지 않는다(**Fail-Closed**). | ③ "보는 사람이 '고칠 게 있다'고 하면 쓰는 사람이 고쳐야죠. 그런데 끝없이 주고받으면 안 되고, 한 번 고쳐도 안 되면 멈추고 알려 주세요. 보는 사람 답이 이상하게 와서 통과인지 아닌지 모르겠으면, 통과로 치면 절대 안 돼요." | 항상 `FIX`를 반환하는 검토자(또는 `FakeProvider`) 실행 시 `writer` → `reviewer` → `writer#2` → `reviewer#2` **총 4회 호출 후 즉시 중단**(`editor` 미실행), 이상한 응답(`"음 잘 모르겠네요"`) 반환 시 `passed=False`(`✘`)로 판정되는지 `pytest` 확인 |
| **R4** | 파이썬 코드를 수정하지 않고 `crew.yaml` 설정 파일만 수정하여 역할 지시문을 바꾸거나 새로운 역할(예: `translator`)을 추가할 수 있다. | ④ "역할 지시문을 바꾸거나, 영어 번역 담당 같은 역할을 하나 더하는 건 개발자한테 부탁하지 않고 설정 파일만 고쳐서 하고 싶어요." | `crew.yaml` 끝에 `translator` 역할을 추가한 뒤 코드 변경 없이 실행했을 때 TUI 탭이 4개(`writer`, `reviewer`, `editor`, `translator`)로 늘어나고 번역 결과가 표시되는지 확인 |
| **R5** | 실행할 때마다 질문, 각 단계(라운드별 역할, 입력, 출력, 통과 여부, 소요 시간), 최종 상태를 `runs/*.json` 파일로 저장한다. | ⑤ "나중에 '그때 검토자가 뭐라고 했지?' 하고 찾아볼 수 있게, 돌릴 때마다 기록을 남겨 주세요." | 1회 실행 후 `runs/` 디렉토리에 타임스탬프 기반 JSON 파일이 생성되고, 내부에 `question`, `steps` 배열(`role`, `input`, `output`, `elapsed_sec`, `status`), `final_status` 필드가 기록되었는지 확인 |

---

## 2. 숨은 요구 (요청에 직접 없지만 없으면 안 되는 것)

1. **검토자 응답 규격 (첫 줄 `PASS` / `FIX`)**:
   - 자유 형식 텍스트만으로는 프로그램이 통과 여부를 결정론적으로 판별할 수 없다.
   - 검토자 프롬프트와 파서에 **첫 줄을 반드시 `PASS` 또는 `FIX`로 시작**하도록 규격을 강제하고, 둘 다 아니면 **Fail-Closed 원칙**에 따라 무조건 `FIX`(`passed=False`)로 처리한다.
2. **가짜 LLM (`FakeProvider`) 단위 테스트 (비용 절약 및 엣지 케이스 검증)**:
   - "프로그램을 고칠 때마다 테스트하느라 돈이 나가는 건 싫어요"를 만족하려면 LLM 호출부를 추상화(`LLMProvider` 프로토콜/인터페이스)하여 `OpenAIProvider`와 `FakeProvider`를 교체할 수 있어야 한다.
   - `pytest`는 네트워크/OpenAI API 호출 없이 `FakeProvider`만으로 100% 동작하며, 정상 통과(`PASS`), 1회 수정 후 통과(`FIX` → `PASS`), 2회 연속 실패(`FIX` → `FIX`), 비정상 응답(Fail-Closed) 시나리오를 모두 검증한다.
3. **고쳐 쓰기 데이터 페이로드 (`처음 질문` + `이전 초안` + `검토 의견`)**:
   - 작성자가 재작성(`writer#2`)할 때 단순히 처음 질문만 다시 주면 같은 실수를 반복한다.
   - 오늘 오전 n8n Lab 02 계약과 동일하게, 재작성 입력에는 **원본 질문(`question`/사실) + 이전 초안(`previous_draft`) + 검토자 지적 사항(`feedback`)** 세 가지를 모두 조합해 전달해야 한다.
   - 재작성 횟수 제한은 `crew.yaml`의 `max_revisions: 1` 설정으로 분리한다.
4. **API 키 유출 방지 (환경 변수 격리)**:
   - `OPENAI_API_KEY`는 오직 실행 환경 변수(`os.environ`)에서만 읽으며, `crew.yaml`, 소스 코드, 콘솔 출력, `runs/*.json` 실행 로그 어디에도 키 문자열이 기록되지 않도록 격리한다. 기본 모델은 `gpt-4.1-mini`를 사용한다.
5. **TUI 비동기 렌더링 (화면 멈춤 방지)**:
   - 역할 3~4개가 순차적으로 LLM을 호출하면 총 수 초~십수 초가 걸린다.
   - Textual UI 메인 이벤트 루프가 블로킹되지 않도록 비동기 워커(`@work` / `asyncio.to_thread`)에서 파이프라인을 실행하고, **각 역할 실행이 끝날 때마다 즉시 탭이 생성·갱신**되도록 콜백(`on_step_complete`) 구조를 갖춘다.

---

## 3. 범위 밖 (오늘 50분 안에 하지 않을 것)

- **n8n 웹훅 직접 연동**: 오늘 오전 n8n 컨테이너(`my-writer`, `my-reviewer`)를 HTTP로 직접 호출하지 않고 Python 내장 파이프라인으로 독립 실행한다.
- **배치(Batch) 다중 질문 동시 실행**: 한 번에 하나의 질문을 받아 순차 실행하는 것에 집중한다.
- **멀티 벤더 LLM 라우팅**: OpenAI(`gpt-4.1-mini`)와 테스트용 `FakeProvider`만 지원하며, Anthropic/Ollama 등 다중 벤더 설정은 포함하지 않는다.
- **복잡한 그래프/병렬 분기 엔진**: 작성자 ↔ 검토자 1회 재시도 루프와 이후 후속 역할(`editor`, `translator` 등)의 직렬 파이프라인만 다루며, 임의의 DAG 병렬 분기는 범위에서 제외한다.

---

## 4. 만드는 순서 (단계별 명세 및 이유)

화면(TUI), 실행 기록(`runs/*.json`), 고쳐 쓰기 로직이 모두 **동일한 코어 데이터 구조(`CrewConfig`, `StepResult`, `RunRecord`)** 위에서 돌아가야 중복 작업이 없다. 따라서 **Core 엔진 → 검토/재작성/기록 → TUI** 순서로 상향식(Bottom-Up) 구현한다.

### 1단계: Core 파이프라인 & YAML 로더 & CLI (`--plain`) [R1]
- **구현 내용**:
  - `crew.yaml` 스키마 설계 및 로더 구현 (`max_revisions`, `model`, `roles`: `name`, `kind`[`writer`/`reviewer`/`step`], `prompt`, `inputs`).
  - `LLMProvider` 인터페이스 및 `FakeProvider`, `OpenAIProvider`(`gpt-4.1-mini`, `OPENAI_API_KEY` 환경 변수 전용) 구현.
  - 앞 역할의 출력을 다음 역할의 입력 컨텍스트로 전달하는 순차 실행 엔진 구현.
  - `uv run tcrew "질문" --plain` 명령으로 TUI 없이 터미널 표준 출력에 각 역할의 결과를 순서대로 출력.
- **이유**: 가장 먼저 역할 체이닝과 `FakeProvider` 기반 테스트 뼈대를 완성해야 이후 단계를 비용 없이 빠르게 검증할 수 있다.
- **확인**: `uv run tcrew "메일 서버 점검 공지" --plain` 및 `uv run pytest -q` (R1 호출 순서 검증).

### 2단계: 검토 판정 (`PASS`/`FIX`) & 1회 고쳐 쓰기 & 기록 (`runs/*.json`) [R3, R5]
- **구현 내용**:
  - 검토자 응답 첫 줄 파서 구현: `PASS`면 통과(`passed=True`), `FIX`면 수정 요청(`passed=False`), 그 외 알 수 없는 형식이면 **Fail-Closed**로 `passed=False` 처리.
  - `passed=False`일 때 `max_revisions`(기본 1) 한도 내에서 직전 작성자(`writer#2`)에게 `원본 질문 + 이전 초안 + 검토 의견`을 전달해 재작성 후 재검토(`reviewer#2`) 수행.
  - 재검토에서도 `passed=False`이면 후속 역할(`editor` 등)을 실행하지 않고 즉시 중단(`halted`).
  - 매 실행 결과를 `runs/YYYYMMDD-HHMMSS-<slug>.json`에 자동 저장(API 키 제외).
- **이유**: TUI를 붙이기 전에 핵심 비즈니스 로직(검토 루프, Fail-Closed, JSON 로깅)을 순수 함수/클래스 단위에서 완전히 검증하기 위함이다.
- **확인**: `pytest`로 `PASS`, `FIX->PASS`, `FIX->FIX(4회 호출 후 중단)`, `이상한 답->Fail-Closed`, `runs/*.json` 생성 여부 확인.

### 3단계: Textual TUI 화면 & 역할별 탭 & 동적 YAML 반영 [R2, R4]
- **구현 내용**:
  - Textual 기반 TUI 앱 구현: 상단 헤더(`crew.yaml` 역할 수 표시), 중앙 `TabbedContent` / `TabPane` (각 실행 스텝별 `<역할명> ✔/✘ <초>s` 탭 제목과 본문), 하단 질문 `Input` 및 단축키(`Enter` 실행, `q` 종료).
  - 비동기 실행 워커를 통해 LLM 호출 중 UI 멈춤을 방지하고, 역할 하나가 끝날 때마다 실시간으로 탭을 추가.
  - 하드코딩된 역할 이름 없이 `crew.yaml`에 정의된 모든 역할을 동적으로 실행·렌더링하여 `translator` 역할 추가 시 코드 수정 없이 탭이 확장되도록 구현.
- **이유**: 이미 검증된 1·2단계 코어 엔진의 콜백을 TUI 위젯에 연결하기만 하면 되므로 UI 디버깅 시간을 최소화할 수 있다.
- **확인**: `uv run tcrew` 실행, 탭 전환 확인, `crew.yaml`에 `translator` 추가 후 탭 4개 동작 확인.

---

## 5. VIBE-Q와 비교 및 설계 메모

- **일치한 핵심 요구**:
  - R1~R5의 5대 기능 요구 사항과 6가지 숨은 요구(`PASS`/`FIX` 규격, `FakeProvider` 무과금 테스트, 재작성 시 `원본+초안+피드백` 전달, `max_revisions: 1` 설정화, 환경 변수 키 격리, 비동기 TUI 탭 갱신)가 `VIBE-Q-TCREW.md`의 기준과 정확히 부합함.
- **내가 더 구체화한 설계 포인트**:
  - **역할 동작 타입(`kind` 또는 역할 간 참조 규칙) 일반화**: R4에서 `translator` 같은 새 역할을 코드 수정 없이 추가하면서도 R3의 `writer ↔ reviewer` 재작성 루프가 자연스럽게 동작하도록, `crew.yaml`에서 각 역할이 어떤 역할의 출력을 입력(`inputs`)으로 받는지 명시적으로 선언하는 구조를 채택함.
  - **2차 검토 실패 시 후속 역할 차단(Fail-Safe)**: 오전 n8n 실습의 `담당자 확인(published: false)` 원칙을 그대로 가져와, `reviewer#2`에서도 실패하면 `editor`나 `translator`를 실행하지 않고 즉시 파이프라인을 멈추며 `runs/*.json`에 실패 상태를 기록하도록 명세함.
