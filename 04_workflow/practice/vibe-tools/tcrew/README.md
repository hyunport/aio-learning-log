# tcrew · 터미널 기반 LLM 역할 협업 TUI 도구

`tcrew`는 n8n 공지 팀(작성자 → 검토자 → 편집자)의 협업 파이프라인과 Fail-Closed 안전 철학을 파이썬 및 Textual TUI 기반으로 터미널에서 경량 실행할 수 있도록 구현한 도구입니다.

---

## 1. 주요 특징

- **R1. 순차적 파이프라인 실행**: `crew.yaml`에 정의된 역할 순서대로 LLM을 호출하며, 앞 역할의 출력이 다음 역할의 컨텍스트로 자동 전달됩니다.
- **R2. Textual TUI 기반 역할별 탭**: 각 역할의 실행 결과와 소요 시간을 개별 탭으로 분리하여 표시 (`<역할명> ✔/✘ <소요시간>s`).
- **R3. 1회 한정 재작성 및 Fail-Closed 안전장치**: 검토자(`reviewer`)가 `FIX`를 내면 최대 1회(`max_revisions: 1`)만 재작성 루프를 돌며, 응답이 모호하거나 알 수 없는 형식일 경우 절대로 통과시키지 않고 즉시 중단(`halted`)합니다.
- **R4. 코드 수정 없는 무중단 역할 확장**: 파이썬 코드 수정 없이 `crew.yaml`에 `translator` 등 새 역할을 추가하는 것만으로 TUI 탭과 실행 파이프라인이 자동 확장됩니다.
- **R5. 실행 감사 로그(Audit Run Log)**: 실행할 때마다 전체 질의, 스텝별 입출력, 소요 시간, 판정 내역을 `runs/run-YYYYMMDD-HHMMSS.json`에 영구 기록하며 API 키는 절대 유출되지 않습니다.
- **FakeProvider 탑재**: 단위 테스트 및 로컬 검증 시 API 키 및 LLM 과금 없이 0초 만에 100% 검증 가능.

---

## 2. 빠른 시작 (Quick Start)

### 1) 설치
```bash
cd ~/vibe/tcrew
uv sync
```

### 2) 테스트 실행 (비용 없음, FakeProvider)
```bash
# 전체 단위 테스트 53개 실행 (0.3초 소요)
uv run pytest -v

# CLI 순차 모드로 가짜 LLM 실행
uv run tcrew "VPN 인증서 교체 공지를 써 줘" --plain --provider fake
```

### 3) TUI 화면 실행
```bash
# 가짜 LLM 모드로 TUI 실행 (질문 인자 전달)
uv run tcrew "VPN 인증서 교체 공지를 써 줘" --provider fake

# 또는 질문 없이 빈 입력창으로 TUI 실행
uv run tcrew --provider fake
```

### 4) 실제 OpenAI LLM 실행 (`gpt-4.1-mini`)
```bash
# 환경 변수에 API 키 설정 후 실행
export OPENAI_API_KEY="sk-..."
uv run tcrew "메일 서버 점검 안내 공지" --plain
```

---

## 3. 명령줄 옵션

| 옵션 | 설명 |
| --- | --- |
| `[question]` | 역할들에게 맡길 질문 (생략 시 TUI 입력창에서 대기) |
| `--plain` | TUI 화면 없이 터미널 표준 출력으로 각 역할 결과를 순차 출력 |
| `--provider {openai,fake}` | LLM 제공자 (`fake`는 비용 없는 테스트용, 기본: `openai`) |
| `--config PATH` | 역할 설정 파일 경로 (기본: `crew.yaml`) |
| `--runs-dir DIR` | 실행 감사 로그를 저장할 디렉토리 (기본: `runs`) |

---

## 4. TUI 단축키 안내

- **Enter**: 질문 입력창에서 실행 시작
- **Escape**: 입력창에서 나와 상단 탭으로 포커스 이동 (좌우 화살표로 탭 전환)
- **q** 또는 **Ctrl+C**: 프로그램 종료
