# tretry IMP-PLAN

`Doc/SPEC.md`의 요구를 단계로 나눈 순서. 원칙: **엔진(백엔드) 먼저, 화면(TUI)은 나중** — 화면은 기록 파일을 읽어 보여 주기만 한다.
한 단계 = 요청 한두 번 + 확인 + IMP-PLAN 체크 + `git commit` (10분 안팎). 다음 단계는 사람이 말할 때까지 하지 않는다.

## 파일 구조 (목표)

```text
pyproject.toml            # [project.scripts] tretry = "tretry.cli:main", 의존성 textual, dev 의존성 pytest
src/tretry/
  retry.py                # 엔진: Policy, Outcome, Result, run_with_retry() — 명령도 HTTP도 모름
  runners.py              # 실행기: command(argv, timeout) · http(method, url, ..., timeout) → Outcome
  log.py                  # 기록: redact(), Logger(append JSON Lines), read_log(), stats(), breaker 판단
  cli.py                  # 인자 읽기(`--` 앞만), 진행 줄(stderr), 출력(stdout), 종료 코드, --json
  app.py                  # Textual TUI (tretry log)
tests/
  test_retry.py · test_runners.py · test_cli.py · test_log.py · test_app.py
```

엔진 약속 (모든 단계 공통):
- `Outcome(ok, retryable, error, status=None, retry_after=None, output="")` — 한 번 해 본 결과. 다시 할 수 있나는 **실행기가** 정한다.
- `run_with_retry(attempt, policy, *, fallback=None, sleep, clock, rand, on_attempt=None) → Result(ok, stopped, attempts, used_fallback, output, seconds)`
- `attempt(timeout)`은 시도 하나를 하고 `Outcome`을 돌려준다. `sleep` · `clock` · `rand`는 인자 — 테스트는 가짜를 넣는다 (R13).

## 엔진 1단계 · 다시 하기 · 대체 · 종료 코드 (R1 · R2 · R3 · R4 · R12 · R13)

- [x] `uv init --package` 모양의 프로젝트, `pyproject.toml`에 `tretry = "tretry.cli:main"`, `uv add textual`, `uv add --dev pytest`
- [x] `retry.py`: `Policy(tries=3, backoff=0.5, max_wait=30, jitter=0)`, `wait(i, r) = min(backoff × 2^(i-1), max_wait) × (1 - jitter × r)`
- [x] `retry.py`: `run_with_retry` — ok면 멈춤(`ok`), `retryable=False`면 멈춤(`not-retryable`, 대체 안 함), 횟수를 다 쓰면 대체(있으면) 또는 `exhausted`
- [x] `runners.command(argv, timeout)`: `subprocess.run(..., capture_output, timeout)`. 종료 코드 ≠ 0 · 시간 초과(`timeout 0.3s`)는 retryable, 명령 없음(`FileNotFoundError` · `PermissionError`)은 not-retryable
- [x] `runners.fallback(cmd)`: 셸로 한 번 실행, 출력과 성공 여부
- [x] `cli.py`: `tretry [--tries --backoff --max-wait --jitter --timeout --fallback --json] -- <명령>`. `--` 앞만 tretry 옵션, 뒤는 그대로
- [x] `cli.py`: 진행 줄 `#1  0.00s  ✘ exit 1 · 0.01s` · 결과 줄 `result: ok · 3 tries · 3.56s` (대체면 `ok by the fallback`)는 **stderr**, 성공한 시도/대체의 출력만 **stdout**
- [x] `cli.py`: 종료 코드 0 · 1 · 2 · 3. 쓰는 법 틀림(`--` 없음 · 명령 비어 있음 · 숫자 아님) → 2 + `put the command after --`. `--json` → stdout에 `{exit_code, result, stopped, attempts, fallback, seconds, output}`
- [x] tests (가짜 sleep · clock · rand, 진짜 기다림 없음):
  - 두 번 실패 후 성공 → 시도 3 · 기다림 [0.5, 1.0]
  - `backoff 1 · max_wait 4 · tries 5` → [1, 2, 4, 4]. `jitter 0.5` · r=1.0 → [0.25, 0.5]
  - not-retryable → 시도 1 · 대체 안 부름
  - 다 실패 + 대체 → `used_fallback` · 대체 실패 → 실패
  - cli: `-- false` 3번 · 1, `-- echo --tries 9` → stdout `--tries 9`, 인자 없음 → 2, `-- no-such-cmd-xyz` → 3, `--json` 모양
  - `--timeout 0.3 -- sleep 5` (이것만 진짜 0.3초)
- 확인:
  ```bash
  uv run pytest -q                                                    # R13: 10초 안
  uv run tretry --tries 3 --backoff 0.2 -- false; echo "exit $?"      # R1 · R2: 3번, 0.2 → 0.4, exit 1
  uv run tretry --tries 1 --timeout 0.3 -- sleep 5; echo "exit $?"    # R3: timeout 0.3s, exit 1
  uv run tretry --tries 2 --backoff 0 --fallback "echo cached" -- false; echo "exit $?"   # R4: cached, exit 0
  uv run tretry; echo "exit $?"                                       # R12: exit 2
  uv run tretry --json --backoff 0 -- false                           # R12: exit_code 1 · stopped exhausted
  ```

## 엔진 2단계 · HTTP · 멱등 키 · 기록 (R5 · R6 · R8)

- [x] `runners.http(method, url, body, headers, timeout)`: `urllib.request`. 2xx ok, 5xx · 408 · 425 · 429 · `URLError`(연결 실패) · 시간 초과는 retryable, 그 밖 4xx는 not-retryable. `Retry-After`(초)를 `retry_after`로
- [x] `retry.py`: `retry_after`가 있으면 그 값을 기다림으로 (`max_wait` 상한)
- [x] `cli.py`: `tretry [옵션] http <METHOD> <url> [--body JSON|@파일] [--header "K: V"]...`. 본문이 JSON이 아님 → 2. 본문이 있으면 `Content-Type: application/json`. HTTP 기본 timeout 10초
- [x] `cli.py`: `--idem-key auto|<값>` → 실행 시작에 **한 번** 정함, 헤더 `Idempotency-Key`. `--body-key <필드>` → 본문 객체의 그 필드에도. `--body-key`만 · 본문이 객체가 아님 → 2
- [x] `log.py`: `redact(text)` — `sk-…` · `Bearer …` · `api_key=` · `token=` · `password=`의 값 → `***`
- [x] `log.py`: `Logger` — 시도마다 한 줄 `{at, run, kind, target, attempt, started, seconds, ok, error, status, waited, fallback, final, result}`. 대상 · 오류는 redact, 헤더 값은 남기지 않음. 위치 `--log` > `$TRETRY_LOG` > `~/.tretry/log.jsonl`, 폴더 없으면 만듦
- [x] tests (가짜 서버 = `http.server`를 스레드로, 응답 순서를 정해 둠):
  - 500 → 201: 시도 2 · 0. 400 + 대체: 시도 1 · 3 · 대체 출력 없음. 429 + `Retry-After: 3` → 기다림 [3]. `Retry-After: 100` · `max_wait 5` → [5]
  - 응답 지연 + timeout 0.2 → retryable. 닫힌 포트 → retryable
  - 500 · 500 · 201 동안 서버가 본 `Idempotency-Key` 3개가 모두 같음 · 본문 `key`와 같음
  - 기록: 3줄 · `attempt` 1 · 2 · 3 · 마지막만 `final`. `?api_key=secret123` + `Authorization: Bearer sk-abc` → 파일에 `secret123` · `sk-abc` 없음
  - 모든 테스트가 `--log`/`TRETRY_LOG`로 임시 파일에
- 확인 (데이터 API, `L=~/port-aio/aio-01d4-stu/Last3Mon/76`):
  ```bash
  uv run pytest -q
  (cd $L && uv run tools/flow.py fault tickets flaky)
  uv run tretry http POST http://localhost:8800/tickets --body '{"title": "vibe test", "requester": "나"}' \
    --idem-key vibe-001 --body-key key --backoff 0.3; echo "exit $?"          # R5 · R6: 500 → 201, exit 0
  uv run tretry http POST http://localhost:8800/tickets --body '{"title": "vibe test"}' \
    --idem-key vibe-001 --body-key key                                       # R6: 200 duplicate: true
  uv run tretry http POST http://localhost:8800/tickets --body '{}' --fallback "echo cached"; echo "exit $?"   # R5: 400, exit 3, cached 없음
  (cd $L && uv run tools/flow.py fault tickets ok)
  tail -3 ~/.tretry/log.jsonl                                                # R8
  ```

## TUI 1단계 · 기록 보기 (R11)

- [x] `log.py`: `read_log(path)` (깨진 줄은 건너뜀), `rank_targets(rows)` — 대상마다 runs · 실패한 시도, 실패 많은 순 (R9 `stats`의 앞부분)
- [x] `app.py`: Textual 앱. 왼쪽 `DataTable` 대상 순위, 오른쪽 `DataTable` 고른 대상의 시도들(run · try · at +s · result · error). `RowHighlighted`로 오른쪽 다시 채움
- [x] 키: `f` 실패만 켜고 끄기, `r` 다시 읽기, `q` 끝. 맨 아래 줄 `N run(s) · M tr(ies) · [f] failed only · [r] reload`
- [x] `cli.py`: `tretry log [--log 파일]`
- [x] tests: `App.run_test()` — 대상 2개(실패 3 · 0) 기록 → 왼쪽 첫 줄이 실패 3인 대상, 오른쪽에 그 시도들. `f` → 오른쪽에 ok 줄 없음
- 확인:
  ```bash
  uv run pytest -q
  uv run tretry log        # 눈으로: 순위 · 고르기 · f · r · q
  ```

## 설치 (R14)

- [x] `uv tool install --editable .`
- [x] `uv tool list`에 `tretry`, `which tretry` → `~/.local/bin/tretry`
- 확인:
  ```bash
  cd /tmp && tretry --help && tretry --tries 2 --backoff 0 -- false; echo "exit $?"
  ```

## 엔진 3단계 · 마감 · 순위 · 회로 차단 (R7 · R9 · R10) — 8교시 뒤 · 집에서

- [x] 마감(R7): `--deadline S`. 기다리기 전에 `clock() + 기다림`이 마감을 넘으면 멈춤(`deadline`). 시도마다 시간 제한 = min(`--timeout`, 남은 시간)
- [x] 순위(R9): `log.stats(rows)` — 실행(`run`) 단위로 묶어 runs · ok%(대체 없이) · tries/run · failed · fallbacks · p95 실행 시간. `tretry stats [--json]`. TUI 왼쪽 표도 이 함수로
- [x] 회로 차단(R10): 실행 전에 기록에서 그 대상의 최근 60초 시도(대체 제외) 마지막 N개가 모두 실패면 시도 0번 → 대체 또는 1(`breaker`). `--breaker N`(기본 5), 0은 끔. 시계는 인자로
- [x] tests:
  - 가짜 시계 · 시도마다 3초 · `backoff 1 · deadline 7` → 시도 2 · `deadline`. `timeout 3 · deadline 5` → 두 번째 시도 timeout 1.5쯤
  - 대상 A 실행 3번(대체 / 2번째에 성공 / 1번에 성공) → runs 3 · tries/run 2.00 · failed 4 · fallbacks 1 · ok 67%, A가 첫 줄
  - 실패 5줄(30초 전) → 시도 0 · `breaker open` · 대체 출력. 70초 뒤 → 시도함. 대체가 성공해도 다음 실행은 여전히 차단
- 확인:
  ```bash
  uv run pytest -q
  (cd $L && uv run tools/flow.py fault tickets slow)
  tretry http POST http://localhost:8800/tickets --body '{"title": "deadline test"}' --idem-key dl-1 --body-key key \
    --timeout 3 --deadline 5; echo "exit $?"                  # R7: 5초쯤 deadline, exit 1
  (cd $L && uv run tools/flow.py fault tickets error)
  for i in 1 2; do tretry --backoff 0 http POST http://localhost:8800/tickets --body '{"title": "x"}' --idem-key br-$i --body-key key; done
  tretry --backoff 0 --fallback "echo queued-locally" http POST http://localhost:8800/tickets --body '{"title": "x"}' --idem-key br-3 --body-key key
                                                              # R10: 0 tries · breaker open · queued-locally, exit 0
  (cd $L && uv run tools/flow.py fault tickets ok)
  tretry stats                                                # R9
  ```
