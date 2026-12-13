# tbench IMP-PLAN

> 원칙: **엔진(백엔드)을 먼저 만들고 `pytest` · `--plain`으로 검증한 뒤, 화면(TUI)을 연결한다.**
> 50분 우선 목표: **엔진 1단계(R1·R6·R7·R8) + R3(저장·비교) + TUI 1단계(R2) + 설치(R14)**

## 엔진 1단계 · 부르고 재기 (R1 · R6 · R7 · R8)
- [x] 프로젝트 초기화 (`pyproject.toml`, `src/tbench/`, `[project.scripts] tbench = "tbench.cli:main"`)
- [x] `runner`: 한 번 부르기(`call_once`) 및 N번 순차/콜백 실행(`run_benchmark`) → `{i, status, seconds, error_kind, note, timings}` 반환, `--warmup N` 지원
- [x] `stats`: `percentile`(nearest-rank)로 `p50` · `p95` · `max` · **첫 호출 제외 p50**(`p50_without_first`) · 실패 종류별 수(`connect`, `timeout`, `http_5xx`, `http_4xx`) 집계
- [x] `redact`: `--header "K: V"` 파싱 및 `Authorization`/API 키(`sk-...`)를 `***`로 마스킹하는 유틸리티
- [x] 가짜 서버(`fake_server`) pytest fixture: 지연 응답, N번째마다 500/400, 첫 응답만 느림, `timings` 포함 응답, 닫힌 포트(`connect`) 및 `--timeout` 초과 검증
- [x] CLI `--plain` 출력 모드 구현 (`tbench <url> [--body-file ...] -n N [--warmup W] [--timeout T] [--header ...] --plain`)
- 확인:
  - `uv run pytest -q tests/test_engine_stage1.py`
  - `uv run tbench http://localhost:5678/webhook/my-helpdesk --body-file ~/port-aio/aio-01d4-stu/Last3Mon/72/requests/faq-vpn-nocache.json -n 5 --plain`

## 엔진 2단계 · 남기고 비교 (R3 · R13 · R11)
- [x] `storage`: 결과 JSON 저장(`--save <파일>` 및 `~/.tbench/history/` 자동 보관) — `url`, `method`, `body_sha256`, `n`, `concurrency`, `warmup`, `started_at`, 마스킹된 `headers`, `summary`, `runs` 포함
- [x] `compare`: `tbench compare <a.json> <b.json>` 명령 — `p50` · `p95` · `max` · 실패 수의 전·후 값과 변화율(`%`) 표 출력, `url` · `body_sha256` · `n`이 다르면 경고 줄 출력
- [x] `jsonl`: `--log <파일.jsonl>` 옵션으로 매 호출이 끝날 때마다 한 줄씩(`timestamp`, `i`, `status`, `seconds`, `error_kind`, `note`) 즉시 기록 (키 마스킹 적용)
- [x] `history`: `tbench history` 명령으로 기본 저장 폴더(`~/.tbench/history/`)의 측정 기록을 최신순 표(날짜 · URL · N · p50 · p95 · 실패)로 출력
- 확인:
  - `uv run pytest -q tests/test_engine_stage2.py`
  - `uv run tbench <url> --body-file x.json -n 5 --plain --save before.json --log runs.jsonl`
  - `uv run tbench compare before.json after.json`
  - `uv run tbench history`

## 엔진 3단계 · 동시 · 기준 · 응답 분석 · 설정 (R4 · R10 · R9 · R12)
- [x] `concurrency`: `--concurrency k` 옵션으로 동시에 최대 k개 요청을 실행하고 완료되는 순서/번호대로 콜백 전달 (R4)
- [x] `timings`: 응답 본문에 `timings` dict가 있으면 단계별(`classify_ms`, `data_ms`, `answer_ms`, `review_ms`, `total_ms` 등) 평균(ms) 집계 및 표시, 없으면 숨김 (R9)
- [x] `gate`: `--max-p95 <초>`, `--max-failures <수>` 지정 시 마지막에 `PASS` / `FAIL` 한 줄 출력 및 종료 코드 `0` / `1` 반환 (R10)
- [x] `profile`: `tbench profile save <이름> <url> [--body-file ...]` 및 `tbench run <이름>` (`~/.tbench/profiles.json`에 본문 절대 경로와 옵션 저장) (R12)
- 확인:
  - `uv run pytest -q tests/test_engine_stage3.py`
  - `uv run tbench profile save vpn http://localhost:5678/webhook/my-helpdesk --body-file ~/port-aio/aio-01d4-stu/Last3Mon/72/requests/faq-vpn-nocache.json`
  - `uv run tbench run vpn -n 5 --plain --max-p95 2.5; echo $?`

## TUI 1단계 · 오는 대로 보이기 (R2)
- [x] Textual 앱(`TBenchApp`) 기본 레이아웃 구성:
  - 상단 제목 줄 (`tbench · POST /path · N회 · 동시 k`)
  - 실시간 스파크라인(`▁▂▃▄▅▆▇█`) 위젯
  - 실시간 요약 줄 (`완료 i/N   실패 F   p50 ...s   p95 ...s   max ...s  (첫 호출 제외 p50 ...s)`)
  - 호출 결과 표 (`#`, `상태`, `시간`, `메모` — 1번 호출에 `first call` 또는 실패 종류 표시)
  - 하단 `timings` 단계 평균 줄 (있을 때만 표시) 및 단축키 안내 Footer (`[s] 저장  [c] 비교  [h] 기록  [q] 끝`)
- [x] Textual worker(`@work(thread=True)` 또는 async worker)로 엔진을 실행해 호출이 하나 끝날 때마다 화면이 멈추지 않고 표·스파크라인·요약이 즉시 갱신되도록 연결 (`--save` 지정 시 완료 후 자동 저장 및 `[s]` 키 수동 저장 지원)
- [x] Textual pilot 테스트로 결과가 도착할 때마다 표 행 수와 스파크라인·요약이 갱신되는지 검증
- 확인:
  - `uv run pytest -q tests/test_tui_stage1.py`
  - `uv run tbench http://localhost:5678/webhook/my-helpdesk --body-file ~/port-aio/aio-01d4-stu/Last3Mon/72/requests/faq-vpn-nocache.json -n 10`

## TUI 2단계 · 고르기 · 비교 · 기록 화면 (R5 · R3 · R13)
- [x] 요청 파일 고르기 모달/패널(`--requests-dir` 또는 현재 폴더 `requests/*.json`, `~/vibe/turl` 저장분 탐색): 목록에서 하나를 고르면 그 본문으로 벤치마크 재실행 (`[r]` 요청 고르기 또는 URL만 주고 실행했을 때 선택) (R5)
- [x] TUI 내 `[c]` 비교 화면 (최근 저장된 두 결과 또는 선택한 결과 비교 표 표시) 및 `[h]` 기록 목록 화면 (`~/.tbench/history/` 목록 조회) 연결 (R3 · R13)
- [x] Textual pilot 테스트로 요청 선택 · 기록 조회 · 비교 화면 전환 검증
- 확인:
  - `uv run pytest -q tests/test_tui_stage2.py`

## 설치 (R14)
- [x] `uv tool install --editable .` 실행 후 `uv tool list` 및 `which tbench` 확인
- [x] 다른 폴더(`cd ~/port-aio/aio-01d4-stu/Last3Mon/72` 및 `cd /tmp`)에서 `tbench --help`, `tbench ... --save`, `tbench compare` 동작 확인
- 확인:
  - `uv tool install --editable . && cd /tmp && tbench --help`
