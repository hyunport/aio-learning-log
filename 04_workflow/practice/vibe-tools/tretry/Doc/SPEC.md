# tretry SPEC

`Doc/TODO.md`의 할 일을 **확인할 수 있는 요구**로 바꾼 것. 확인 방법은 손으로 셀 수 있는 숫자(시도 수 · 기다린 시간 · 종료 코드 · 기록에 남은 것)로 쓴다.
"가짜 sleep"은 기다린 초를 목록에 적기만 하고 시계를 그만큼 앞으로 돌리는 테스트용 함수, "가짜 서버"는 테스트 안에서 띄우는 작은 HTTP 서버다.

## 1. 요구 (확인할 수 있게)

| 번호 | 요구 | 요청의 어느 말 | 확인 방법 | 꼭 · 나중 |
| --- | --- | --- | --- | --- |
| R1 | `tretry [옵션] -- <명령 ...>`: 명령의 종료 코드가 0이 아니면 `--tries N`번까지 다시 한다 | ① | `--tries 3 --backoff 0 -- false` → 시도 3번 · 종료 코드 1. `-- true` → 시도 1번 · 0. 두 번 실패 후 성공하는 가짜 시도 → 시도 3번 · 0 | 꼭 |
| R2 | i번째 실패 뒤 기다림 = `min(backoff × 2^(i-1), max_wait) × (1 - jitter × r)` (r은 0~1 무작위, 바꿔 끼울 수 있음). jitter는 기다림을 **줄이기만** 한다 | ② | 가짜 sleep · `--tries 3 --backoff 0.5` → 기다림 [0.5, 1.0]. `--tries 5 --backoff 1 --max-wait 4` → [1, 2, 4, 4]. `--jitter 0.5` · r=1.0 → [0.25, 0.5], r=0 → [0.5, 1.0] | 꼭 |
| R3 | `--timeout S`: 한 시도를 S초에 끊는다. 끊긴 것은 다시 할 실패 (명령은 프로세스를 죽이고, HTTP는 응답 대기를 끊음) | ③ | `--tries 1 --timeout 0.3 -- sleep 5` → 오류 `timeout 0.3s` · 종료 코드 1 · 1초 안에 끝. 가짜 서버가 응답을 늦게 줌 + `--timeout 0.2` → 오류 `timeout` · 다시 시도함 | 꼭 |
| R4 | `--fallback "<명령>"`: 다시 하기가 다 실패하면 셸로 한 번 실행해 그 출력을 쓴다. 결과 줄에 `by the fallback`, 기록에 `fallback: true` | ④ | `--tries 2 --backoff 0 --fallback "echo cached" -- false` → stdout `cached` · 종료 코드 0 · 결과 줄에 `by the fallback`. 대체도 실패(`--fallback false`) → 종료 코드 1 | 꼭 |
| R5 | `tretry http <METHOD> <url> [--body JSON\|@파일] [--header "K: V"]...`: 2xx 성공. 5xx · 408 · 425 · 429 · 시간 초과 · 연결 실패는 다시. 그 밖의 4xx는 **1번에 멈추고 대체도 안 함**. 응답에 `Retry-After: 초`가 있으면 그만큼 기다림 (`--max-wait` 상한) | ⑤ | 가짜 서버 500 → 201: 시도 2번 · 0. 400 + `--fallback "echo cached"`: 시도 1번 · 종료 코드 3 · stdout에 `cached` 없음. 429 + `Retry-After: 3` → 기다림 [3]. `Retry-After: 100` · `--max-wait 5` → [5]. 닫힌 포트 → 연결 실패로 다시 시도 | 꼭 |
| R6 | `--idem-key auto\|<값>`: 실행을 시작할 때 키를 **한 번** 정해 모든 시도의 헤더 `Idempotency-Key`에 붙인다 (`auto`는 uuid). `--body-key <필드>`면 본문 JSON의 그 필드에도 같은 값 | ⑥ | 가짜 서버(500 · 500 · 201)가 본 헤더 키 3개가 모두 같음 · 본문 `key`와 같음. `auto`로 두 번 실행 → 실행끼리는 키가 다름. 데이터 API `flaky` + `--idem-key vibe-001 --body-key key` → 500 뒤 201, 같은 명령 다시 → 200 `"duplicate": true` | 꼭 |
| R7 | `--deadline S`: 실행 전체를 S초 안에. 기다림이 끝나는 시각이 마감을 넘으면 기다리지 않고 멈춤. 다음 시도의 시간 제한 = min(`--timeout`, 남은 시간) | ⑦ | 가짜 시계 · 시도마다 3초 걸리는 가짜 시도 · `--backoff 1 --deadline 7` → 시도 2번 · 멈춘 까닭 `deadline` · 종료 코드 1. `--timeout 3 --deadline 5` · 시도마다 timeout → 두 번째 시도 시간 제한 1.5초쯤 | 나중 |
| R8 | 시도마다 기록 파일에 JSON 한 줄: `{at, run, kind, target, attempt, started, seconds, ok, error, status, waited, fallback, final, result}`. 헤더 **값**은 남기지 않고, 대상 · 오류 안의 `sk-…` · `Bearer …` · `api_key=…`/`token=…`/`password=…` 값은 `***` | ⑧ | `-- false` 3번 → 기록 3줄 · `attempt` 1 · 2 · 3 · 마지막 줄만 `final: true`. URL `?api_key=secret123` + `--header "Authorization: Bearer sk-abc"` → 기록 파일에 `secret123` · `sk-abc` 없음, `api_key=***` 있음 | 꼭 |
| R9 | `tretry stats [--json]`: 기록을 실행(`run`) 단위로 묶어 대상마다 runs · ok%(대체 **없이** 된 실행의 비율) · tries/run · 실패한 시도 · 대체 수 · p95 실행 시간, 실패한 시도가 많은 순 | ⑨ | 기록: 대상 A 실행 3번(시도 3번 다 실패→대체 / 1번 실패 후 성공 / 1번에 성공) → A runs 3 · tries/run 2.00 · failed 4 · fallbacks 1 · ok 67%. 대상 B(1번에 성공 1번) → A가 첫 줄. `--json` → 같은 숫자의 목록 | 나중 |
| R10 | 회로 차단: 같은 대상의 최근 60초 안 시도(대체 제외) 중 마지막 N개(`--breaker N`, 기본 5)가 모두 실패면 시도 0번으로 바로 대체. 대체가 없으면 종료 코드 1. `--breaker 0`은 끔. 60초가 지나면 다시 시도 | ⑩ | 기록에 실패 시도 5줄(30초 전) → 시도 0번 · `breaker open` · 대체 출력. 같은 기록인데 가짜 시계가 70초 뒤 → 시도함. 대체가 성공해도 다음 실행은 여전히 차단 | 나중 |
| R11 | `tretry log [--log 파일]`: Textual TUI. 왼쪽 표 = 대상 순위(실패 많은 순), 줄을 고르면 오른쪽 표 = 그 대상의 시도들. `f` 실패만 켜고 끄기, `r` 다시 읽기, `q` 끝 | ⑪ | `run_test`: 대상 2개(실패 3 · 실패 0)인 기록 → 왼쪽 첫 줄이 실패 3인 대상 · 오른쪽에 그 시도들. `f` → 오른쪽에 ok 줄 없음 | 꼭 |
| R12 | 종료 코드: 0 됨(대체로 된 것 포함) · 1 다 실패(마감 · 차단 포함) · 2 쓰는 법이 틀림 · 3 고칠 수 없는 실패. `--json`이면 stdout에 결과 JSON 하나 `{exit_code, result, stopped, attempts, fallback, seconds, output}` | ⑫ | `tretry` (인자 없음) → 2 · `put the command after --`. `-- ` 뒤가 비어 있음 → 2. `--tries abc` → 2. `http POST url --body '{oops'` → 2. `--json -- false` → JSON의 `exit_code` 1 · `stopped` `exhausted` · `attempts` 길이 3 | 꼭 |
| R13 | 테스트에서 기다리지 않는다: 엔진이 `sleep` · `clock` · `rand`를 인자로 받고, HTTP는 테스트 안의 가짜 서버로, 기록은 임시 파일로 | 끝 | `uv run pytest -q` 전체가 10초 안 | 꼭 |
| R14 | `uv tool install --editable .`로 설치해 **어느 폴더에서나** `tretry` | 첫 문단 | `cd /tmp && tretry --help` → usage 출력. `uv tool list`에 `tretry` | 꼭 |

## 2. 숨은 요구

| 숨은 요구 | 어디서 나왔나 | 확인 방법 |
| --- | --- | --- |
| 다시 하기 **엔진**은 명령도 HTTP도 모른다. "한 번 해 보기" 함수를 받아 결과(`ok` · `retryable` · `error` · `status` · `retry_after` · `output`)만 본다. 다시 할 수 있나는 실행기(runner)가 정한다 | ① · ⑤ | 엔진 테스트가 subprocess · 네트워크 없이 가짜 시도 함수만으로 돈다 |
| 명령이 **없으면**(오타, 실행할 수 없음) 다시 하지 않는다 → 고칠 수 없는 실패, 종료 코드 3, 대체 안 함 | ⑤ "몇 번을 해도 똑같은 것" | `-- no-such-cmd-xyz` → 시도 1번 · 3 |
| 대체가 실패를 **가리지 않는다**: 결과 줄 · `--json` · 기록 모두에 "대체로 됨"이 남는다 | ④ "대신 한 거라면 그렇다고" | R4 · R8 확인에 포함 |
| 감싼 명령 · 응답 본문의 출력은 **stdout**, tretry의 진행 줄(`#1 … ✘ exit 1`)은 **stderr**. 출력은 성공한 시도(또는 대체)의 것 하나만 | ⑫ 스크립트 안에서 씀 (`tretry -- curl ... > out.json`) | `-- echo hi` → stdout이 정확히 `hi\n`. 두 번 실패 후 성공해도 stdout에는 성공한 시도의 출력만 |
| 한 실행의 시도 줄을 다시 묶을 수 있어야 한다: 실행마다 `run` id, 마지막 줄 `final: true` | ⑨ · ⑪ 실행당 시도 수 | R8 확인에 포함 |
| 회로 차단은 **대체의 성공**을 대상의 성공으로 세지 않는다 | ⑩ | R10 확인에 포함 |
| `--` **뒤**는 tretry가 읽지 않고 그대로 명령으로 넘긴다 | ① | `-- echo --tries 9` → stdout `--tries 9` · 시도 1번 |
| 기록 파일 위치를 바꿀 수 있다: `--log 파일` > `$TRETRY_LOG` > `~/.tretry/log.jsonl`. 폴더가 없으면 만든다 | 테스트가 내 진짜 기록을 더럽히지 않게 | 테스트는 모두 임시 파일에 씀, 테스트 뒤 `~/.tretry/log.jsonl` 변화 없음 |
| `--body-key`는 본문이 JSON 객체일 때만, `--idem-key` 없이 쓰면 쓰는 법 틀림 | ⑥ | `--body-key key` 만 → 2. `--body '[1,2]' --idem-key x --body-key key` → 2 |

## 3. 범위 밖 (하지 않을 것)

- 여러 대상을 동시에 실행하기, 병렬 재시도
- 회로 차단 상태를 여러 컴퓨터 · 여러 사용자가 함께 쓰기 (기록 파일 하나를 읽을 뿐)
- 메일 · 메신저 알림
- 기록 파일 돌려 쓰기(로테이션), 오래된 줄 지우기
- `Retry-After`의 날짜 형식(`Wed, 21 Oct …`) — 초 형식만 따르고 날짜면 무시하고 backoff
- HTTPS 인증서 설정, 프록시, 쿠키, 리다이렉트 조정 (urllib 기본 동작 그대로)

## 4. 정해 둘 것

| 항목 | 값 | 까닭 |
| --- | --- | --- |
| 기본 횟수 `--tries` | 3 | n8n 노드 `maxTries` 3과 같게 |
| 기본 간격 `--backoff` | 0.5초 (0이면 기다리지 않음) | 오늘 300ms보다 조금 길게, 2배씩 |
| 상한 `--max-wait` | 30초 | 밤 작업에서 한 번 기다림이 30초를 넘지 않게 |
| `--jitter` | 기본 0 (0~1, 예: 0.5면 기다림의 50~100%) | 확인 명령의 숫자가 늘 같게. 밤 작업에서는 `--jitter 0.5`를 권함 |
| `--timeout` | 명령: 기본 없음. HTTP: 기본 10초 | 명령은 원래 오래 걸릴 수 있음, HTTP는 끝없이 기다리면 안 됨 |
| `--deadline` | 기본 없음 | 요청한 사람만 |
| 다시 할 HTTP 상태 | 5xx 전부 · 408 · 425 · 429, 그리고 시간 초과 · 연결 실패 | 그 밖 4xx는 내 요청이 잘못된 것 |
| 다시 할 명령 실패 | 종료 코드 ≠ 0, 시간 초과. 명령 없음 · 실행 권한 없음은 다시 안 함 | |
| 종료 코드 | 0 됨 · 1 다 실패 · 2 쓰는 법 · 3 고칠 수 없는 실패 | 감싼 명령의 종료 코드를 그대로 돌려주지 않음 — 스크립트가 tretry 결과로만 분기 |
| `stopped` 값 | `ok` · `exhausted` · `not-retryable` · `deadline` · `breaker` | `--json`과 기록 마지막 줄의 `result` |
| 대상(`target`) 이름 | 명령: 명령 줄 그대로(비밀 지움). HTTP: `METHOD URL`(비밀 지움) | stats · 차단 · TUI가 같은 이름으로 묶음 |
| 기록 파일 | `~/.tretry/log.jsonl`, 한 줄에 시도 하나 (UTF-8 JSON), 대체도 한 줄(`fallback: true`) | 중간에 죽어도 앞 줄은 남음 |
| 회로 차단 | 창 60초, 마지막 5개 시도가 모두 실패면 열림, `--breaker 0`은 끔 | 60초 지나면 저절로 다시 시도 (half-open) |
| 화면 글자 · 코드 | 영어 | 문서는 한국어 |
| 언어 · 도구 | Python 3.12+, uv, 표준 라이브러리 `subprocess` · `urllib.request`, TUI는 Textual, 테스트는 pytest | |

## 5. VIBE-Q와 비교

VIBE-Q-TRETRY.md 2절 요구 표(R1~R14) · 숨은 요구 표와 견줘 본 것.

| 구분 | 내용 |
| --- | --- |
| 같음 | R1~R14 번호 · 내용이 VIBE-Q와 1:1로 맞음. 50분 목표(R1~R6 · R8 · R11~R14)도 같음 |
| 내가 더 뽑은 것 | 진행 줄은 stderr · 감싼 출력은 stdout (스크립트 파이프용) |
| 내가 더 뽑은 것 | 기록 줄마다 `run` id (VIBE-Q는 `final`만 — 실행을 묶을 열쇠가 필요함) |
| 내가 더 뽑은 것 | 명령 없음 → 종료 코드 3 · 대체 안 함 (VIBE-Q는 "다시 하지 않는다"까지만) |
| 내가 더 뽑은 것 | 대체 명령도 실패 → 종료 코드 1 |
| 내가 더 뽑은 것 | `--body-key`만 있고 `--idem-key`가 없음 · 본문이 객체가 아님 → 2 |
| 내가 더 뽑은 것 | 기본값을 정함: tries 3 · backoff 0.5 · max-wait 30 · jitter 0 · HTTP timeout 10 |
| 내가 더 뽑은 것 | `Retry-After`가 `--max-wait`보다 크면 상한으로 줄임 (VIBE-Q도 "상한까지") · 날짜 형식은 범위 밖 |
| 고칠 것 없음 | VIBE-Q에만 있고 내 SPEC에 없는 요구는 찾지 못함 |
