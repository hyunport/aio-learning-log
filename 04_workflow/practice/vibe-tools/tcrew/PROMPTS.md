# tcrew 바이브 코딩 프롬프트 및 에이전트 협업 기록

이 문서는 `tcrew` 프로젝트를 개발하면서 총괄 PM(`agy0`)과 핵심 개발자(`agy1`, Claude Sonnet 5.5) 간에 오간 프롬프트와 피드백, 그리고 단계별 검증 내역을 기록한 문서입니다.

---

## 0단계: 기획 및 확인할 수 있는 명세 도출 (`SPEC.md`)

- **작성 주체**: 나 (사람) & 총괄 설계
- **핵심 원칙**: 
  - 요청서의 자연어(사람의 말)를 그대로 에이전트에게 통째로 넘기지 않고, 객관적으로 검증 가능한 수치/화면/파일 기준의 5대 요구사항(R1~R5)과 숨은 요구로 변환.
  - 상향식(Bottom-Up) 순서: Core 엔진 ➔ 검토 판정 및 로깅 ➔ Textual TUI 화면

---

## 1단계: Core 파이프라인 & YAML 로더 & CLI (`--plain`) [R1]

### 지시 프롬프트 (`/tmp/agy1_tcrew_phase1.txt`)
```text
당신은 핵심 개발자 agy1 (Claude Sonnet 5.5)입니다.
작업 대상 디렉토리: /Users/k5h00/vibe/tcrew

/Users/k5h00/vibe/tcrew/SPEC.md 의 4절 1단계(R1 구현)를 진행합니다.
UI 화면(TUI)을 만들기 전, 터미널 텍스트 파이프라인 코어를 먼저 구축합니다.

[구현 목표]
1. `crew.yaml`:
   - writer, reviewer, editor 3개 역할 정의 (이름, system_prompt)
2. `src/tcrew/models.py`:
   - RoleConfig, StepResult, CrewRunResult 등 dataclass / Pydantic 모델
3. `src/tcrew/llm.py`:
   - LLMProvider 인터페이스
   - FakeProvider (테스트용, 입력과 역할 이름을 에코)
   - OpenAIProvider (실제 gpt-4.1-mini 호출, 환경 변수 OPENAI_API_KEY 사용)
4. `src/tcrew/pipeline.py`:
   - CrewPipeline 클래스: YAML에서 역할을 읽어 순차 실행. 앞 역할 출력을 다음 역할 입력으로 전달.
5. `src/tcrew/cli.py`:
   - CLI 진입점: `tcrew "<질문>" [--plain]` 옵션 지원.
   - `--plain` 모드 시 콘솔에 각 역할 이름과 결과 텍스트를 순차 출력.
6. `pyproject.toml`:
   - `[project.scripts] tcrew = "tcrew.cli:main"` 등록
7. `tests/test_pipeline.py`:
   - FakeProvider로 `writer` -> `reviewer` -> `editor` 순차 실행 및 데이터 전달을 검증하는 pytest 작성

[확인 명령]
- `uv run pytest -q` 전체 통과
- `uv run tcrew "VPN 인증서 교체 공지를 써 줘" --plain` 동작 확인

완료 후 변경 파일과 검증 결과를 보고해 주세요.
```

### 검증 결과
- `tests/test_pipeline.py` 17개 단위 테스트 100% 통과 (0.04s)
- `FakeProvider`를 통한 무비용 순차 실행 및 CLI 출력 포맷팅 검증 완료.

---

## 2단계: 검토 판정 (`PASS`/`FIX`) & 1회 재작성 & 감사 로그 (`runs/*.json`) [R3, R5]

### 지시 프롬프트 (`/tmp/agy1_tcrew_phase2.txt`)
```text
당신은 핵심 개발자 agy1 (Claude Sonnet 5.5)입니다.
작업 대상 디렉토리: /Users/k5h00/vibe/tcrew

/Users/k5h00/vibe/tcrew/SPEC.md 의 4절 2단계(R3, R5 구현)를 진행합니다.
검토자 판정(PASS/FIX), 1회 한정 재작성 루프, Fail-Closed 안전장치, 실행 감사 로그(runs/*.json)를 완성합니다.

[구현 목표]
1. `src/tcrew/models.py` 확장:
   - `StepResult`: `passed: bool | None = None`, `decision: str | None = None` (PASS / FIX / UNKNOWN) 필드 추가
   - `CrewRunResult`: `halted: bool = False`, `log_path: str | None = None` 필드 추가
2. 검토 판정기 (Review Parser) & Fail-Closed:
   - 검토자(`reviewer` 역할 또는 kind="reviewer")의 출력 첫 줄을 검사:
     - 대소문자 무관하게 첫 줄이 `PASS`로 시작하면: `passed=True`, `decision="PASS"`
     - 첫 줄이 `FIX`로 시작하면: `passed=False`, `decision="FIX"`
     - 그 외 알 수 없는 형식이거나 빈 출력이면: **Fail-Closed** 원칙에 따라 `passed=False`, `decision="UNKNOWN"`
3. 1회 한정 재작성 루프 (`max_revisions`: 기본 1):
   - `reviewer` 단계에서 `passed=False`인 경우:
     - 재작성 횟수가 `max_revisions` 미만이면:
       - 직전 `writer`를 다시 호출: 질문 + 이전 초안 + 검토자 피드백을 전달하여 재작성 (`writer (재작성)` 또는 `writer#2`).
       - 이어서 `reviewer`를 다시 호출하여 재검토 (`reviewer (재검토)` 또는 `reviewer#2`).
     - 재검토에서도 `passed=False`이면 즉시 파이프라인 중단(`halted=True`), 이후 역할(`editor` 등)은 절대 실행하지 않음.
4. 실행 감사 로그 저장 (R5):
   - 실행 완료(또는 중단) 시 `runs/run-YYYYMMDD-HHMMSS.json` 파일로 전체 실행 기록 저장:
     - timestamp, question, ok, halted, roles 실행 순서 및 각 StepResult(역할명, 소요시간, 판정, 입출력 텍스트 등).
     - API 키 등 민감정보는 절대 포함하지 않음.
     - `cli.py`에서 실행 시 생성된 로그 파일 경로 출력.
5. `tests/test_phase2.py`:
   - FakeProvider 커스텀 응답 큐를 활용하여 다음 5가지 시나리오 검증:
     1) 검토자 `PASS` -> 작성자 -> 검토자 -> editor 정상 완주
     2) 검토자 `FIX` 후 재검토 `PASS` -> writer -> reviewer -> writer#2 -> reviewer#2 -> editor 완주 (총 5회 호출)
     3) 검토자 계속 `FIX` -> writer -> reviewer -> writer#2 -> reviewer#2 후 **즉시 중단**(총 4회 호출, editor 미실행, halted=True)
     4) 검토자가 모호한 응답 ("좋아 보이긴 한데...") 반환 -> **Fail-Closed**로 `passed=False` 판정
     5) 실행 후 `runs/run-*.json` 파일이 정상 생성되고 필수 필드가 기록되어 있는지 검증

[확인 명령]
- `uv run pytest -v` 전체 통과 (기존 test_pipeline.py 포함)
- `uv run tcrew "테스트 질문" --plain --provider fake` 정상 동작 확인
```

### 검증 결과
- `tests/test_phase2.py` 추가 후 49개 단위 테스트 100% 통과 (0.07s)
- 알 수 없는 검토 응답 시 Fail-Closed 처리 확인.
- API 키 마스킹(`src/tcrew/redact.py`) 및 `runs/*.json` 포맷팅 검증 완료.

---

## 3단계: Textual TUI 화면 & 역할별 탭 & 동적 YAML 반영 [R2, R4]

### 지시 프롬프트 (`/tmp/agy1_tcrew_phase3.txt`)
```text
당신은 핵심 개발자 agy1 (Claude Sonnet 5.5)입니다.
작업 대상 디렉토리: /Users/k5h00/vibe/tcrew

/Users/k5h00/vibe/tcrew/SPEC.md 의 4절 3단계(R2, R4 구현)를 진행합니다.
Textual 기반 TUI 화면, 실행 스텝별 탭 표시, 동적 YAML 역할 확장, 그리고 CLI 연동을 완성합니다.

[구현 목표]
1. `src/tcrew/ui.py`:
   - Textual `App` 클래스 (`CrewApp`):
     - 상단: `Header` (로드된 역할 목록 및 개수 표시)
     - 중앙: `TabbedContent` 위젯. 스텝 완료 시마다 동적 탭 추가.
       - 탭 제목: `<역할명> ✔/✘ <소요시간>s`
       - 탭 내용: 해당 스텝 출력 본문 (`Static` / `VerticalScroll`)
     - 하단: 질문 입력창(`Input`), 상태 바(`Static`), 단축키 안내(`Footer`)
     - 비동기 워커 (`@work(thread=True)` + `call_from_thread`로 안전한 UI 갱신)
2. 동적 YAML 확장성 (R4):
   - 코드 어디에도 특정 역할 이름을 하드코딩하지 않고, `crew.yaml`의 역할들을 동적으로 렌더링.
3. `src/tcrew/cli.py` 연동:
   - `--plain` 없이 실행 시 Textual TUI 앱(`CrewApp`) 기동.
4. `tests/test_tui.py`:
   - Textual의 `run_test()` 비동기 하네스로 탭 추가, 동적 4번째 역할(`translator`), 입력 제출, FIX 멈춤 검증.
```

### 사후 보완 및 검증 결과
- `agy1`의 쿼터 도달 이후 `agy0`이 바통을 이어받아 `pytest-asyncio` 의존성 추가 및 `tests/test_tui.py` 완성.
- 전체 테스트 스위트 총 53개 100% 통과 (`3.23s`).
