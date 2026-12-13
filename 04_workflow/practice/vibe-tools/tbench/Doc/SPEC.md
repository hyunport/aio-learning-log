# tbench SPEC

## 1. 요구 (확인할 수 있게)

| 번호 | 요구 | 요청의 어느 말 | 확인 방법 | 꼭 · 나중 |
| --- | --- | --- | --- | --- |
| R1 | URL과 본문 파일(`--body-file`, JSON)을 받아 N번(`-n N`) 부르고, 한 번마다 상태 · 시간, 끝에 `p50` · `p95` · `max` · 실패 수를 출력한다 (`--plain` 텍스트 출력 지원). | ① | `tbench <url> --body-file x.json -n 10 --plain` 실행 시 호출별 줄과 요약 줄 출력 확인. 백분위 단위 테스트(1~10초 → p50=5.0, p95=10.0) 통과, 가짜 서버(3번째마다 500) `n=6` 실행 시 `실패 2` 확인. | 꼭 |
| R2 | Textual TUI: 결과가 **오는 대로** 표에 한 줄씩 추가되고, 상단에 스파크라인(`▁▂▃▄▅▆▇█`)과 실시간 요약(`완료 i/N · 실패 · p50 · p95 · max`)이 갱신된다. | ② | `tbench <url> --body-file x.json -n 20` 실행 시 가짜 서버(지연 0.2~0.5초)에서 화면이 멈추지 않고 한 줄씩 늘어나는지, pilot 테스트로 위젯 갱신이 되는지 확인. | 꼭 |
| R3 | 결과를 JSON으로 저장(`--save <파일>` 또는 TUI `[s]`)하고, `tbench compare <a.json> <b.json>`으로 두 파일의 `p50` · `p95` · `max` · 실패 수 차이(절대값 및 변화율 `%`)를 표로 출력한다. URL · 본문 해시 · N이 다르면 **경고 줄**을 출력한다. | ③ | `tbench compare a.json b.json` 실행 시 비교 표 출력 확인. 요청 본문(해시)이나 URL·N이 다른 두 파일 비교 시 `경고:` 줄이 출력되는지 테스트로 확인. | 꼭 |
| R4 | 동시에 k개씩 요청을 보낸다 (`--concurrency k`, 기본값 1). | ④ | 가짜 서버 지연 0.3초 × 6번 호출 시 `k=1`은 약 1.8초, `k=3`은 약 0.6초 내에 완료되는지 테스트로 확인. | 나중 |
| R5 | 만들어 둔 요청 고르기: `requests/*.json` 폴더(또는 `~/vibe/turl` 저장 요청)에서 TUI 목록으로 골라 그 본문으로 실행한다. | ⑤ | TUI에서 요청 선택 화면/목록을 열어 파일을 고르면 해당 JSON 본문으로 벤치마크가 실행되는지 확인. | 나중 |
| R6 | 첫 번째 호출을 표의 메모 칸에 `first call`로 표시하고, 요약에 **첫 호출 제외 p50**을 함께 보여 준다. `--warmup N`을 주면 본 측정 전에 N번 미리 호출하고 통계·표에서 제외한다. | ⑥ | 가짜 서버가 첫 응답만 2.0초이고 나머지가 0.1초일 때 표 1번 줄에 `first call` 표시 및 `첫 호출 제외 p50`이 0.1초로 계산되는지 확인. `--warmup 1`이면 2.0초 호출이 측정 시간 목록에서 빠지는지 확인. | 꼭 |
| R7 | 실패 종류를 나누어 센다: `connect`(연결 거부·실패) · `timeout`(`--timeout` 초과) · `http_5xx`(500~599) · `http_4xx`(400~499). | ⑦ | 닫힌 포트 호출 → `connect`, 1초 지연 서버에 `--timeout 0.2` → `timeout`, 500 응답 서버 → `http_5xx`, 400 응답 서버 → `http_4xx`로 각각 집계되는지 pytest로 확인. | 꼭 |
| R8 | 머리글 추가(`--header "K: V"` 여러 번 가능)를 지원하고, 저장 파일(`--save`, history)과 기록 파일(`--log`)에서 `Authorization` · `X-API-Key` 등 민감 헤더 값과 `sk-...` 패턴 키는 `***`로 가린다. | 끝 부탁 1 | `--header "Authorization: Bearer sk-test1234567890abcdef" --save out.json` 실행 후 `grep -c "sk-test" out.json` 결과가 `0`인지 확인. | 꼭 |
| R9 | 응답 JSON에 `timings` 객체(`classify_ms`, `data_ms`, `answer_ms`, `review_ms`, `total_ms` 등 숫자 필드)가 있으면 단계별 평균(ms)을 계산해 보여 준다. `timings`가 없는 응답이면 해당 줄을 숨긴다. | ⑧ | `timings`를 반환하는 서버(또는 헬프데스크) 호출 시 `단계 평균: classify ... · data ... · answer ... · total ... ms` 출력 확인, `timings` 없는 응답에서는 표시되지 않는지 확인. | 나중 |
| R10 | 기준 검사: `--max-p95 <초>` · `--max-failures <수>` 옵션을 주면 끝에 `PASS` 또는 `FAIL` 한 줄을 출력하고, **종료 코드 0(통과) · 1(실패)**로 끝난다. | ⑨ | p95가 0.5초인 응답에 `--max-p95 0.2` 실행 시 `FAIL` 및 종료 코드 `1`, `--max-p95 1.0` 실행 시 `PASS` 및 종료 코드 `0` 확인. | 나중 |
| R11 | 한 번 부를 때마다 한 줄씩 JSONL 파일에 기록한다 (`--log runs.jsonl`: 시각 · 번호 · 상태 · 시간 · 실패 종류 · 메모). | ⑩ | `-n 5 --log runs.jsonl` 실행 후 `wc -l runs.jsonl`이 `5`이고 각 줄이 유효한 JSON이며 민감 정보가 마스킹되었는지 확인. | 나중 |
| R12 | 자주 쓰는 설정 저장 및 실행: `tbench profile save <이름> <url> [--body-file ... -n ...]`으로 저장하고, 어느 폴더에서나 `tbench run <이름>`으로 실행한다 (`~/.tbench/profiles.json`에 저장). | ⑪ | 다른 폴더(`/tmp` 등)에서 `tbench run vpn` 실행 시 저장된 URL과 본문 파일(절대 경로 변환)로 실행되는지 확인. | 나중 |
| R13 | 측정 기록 목록: `tbench history` 실행 시 기본 저장 폴더(`~/.tbench/history/`)에 남긴 결과들의 날짜 · URL · N · p50 · p95 · 실패 수를 최신순 표로 보여 준다. | ⑫ | 결과를 두 번 저장한 뒤 `tbench history` 실행 시 두 줄이 출력되고 최신 기록이 위에 오는지 확인. | 나중 |
| R14 | `pyproject.toml`에 `[project.scripts] tbench = "tbench.cli:main"`을 등록하고 `uv tool install --editable .`로 설치해 **어느 폴더에서나** `tbench`로 실행한다. | 첫 문단 | `cd /tmp && tbench --help` 정상 출력 및 `uv tool list`에 `tbench`가 표시되는지 확인. | 꼭 |

## 2. 숨은 요구
- **시간 측정 범위와 실패 시간 분리**: 소요 시간은 요청을 보내기 직전(`time.perf_counter()`)부터 응답 본문을 모두 읽은 시점까지로 잰다. 실패(`connect`, `timeout`, `http_4xx`, `http_5xx`)도 호출 횟수(1회)와 개별 기록에는 포함하되, 정상 응답 분포를 왜곡하지 않도록 성공(HTTP 2xx/3xx) 호출의 시간으로 백분위를 계산한다(모두 실패한 경우 0.0s로 표시).
- **백분위 계산 방법 고정**: 표본 수 N이 작아도 `flow.py bench`와 결과가 일치하도록 **nearest-rank** 방식을 사용하고 테스트로 고정한다.
- **비동기 UI 반응성**: N번 호출이 진행되는 동안 화면이 멈추지 않도록 Textual worker에서 엔진을 실행하고 호출 1건이 완료될 때마다 이벤트/콜백으로 표·스파크라인·요약을 즉시 갱신한다.
- **비교 무결성 메타데이터**: 결과 저장 JSON에는 `url`, `method`, `body_sha256`, `n`, `concurrency`, `warmup`, `started_at`, `headers`(마스킹됨)를 함께 저장해 다른 조건끼리 비교할 때 경고를 띄운다.
- **엔진과 화면(TUI) 분리**: `--plain`, `compare`, `history`, `profile` 명령과 CI/배포 전 자동 검사(R10)는 Textual 화면을 띄우지 않고 엔진만으로 동작해야 한다.
- **과금 없는 로컬 가짜 서버 테스트**: 모든 `pytest` 테스트는 내부에서 띄운 가짜 HTTP 서버(지연, N번째마다 500, 첫 호출만 느림, `timings` 포함 응답 등)만 호출하며 실제 n8n/OpenAI를 호출하지 않는다.

## 3. 범위 밖 (하지 않을 것)
- 그래프를 PNG/SVG 등 이미지 파일로 내보내기
- 웹 브라우저 대시보드 화면
- 한 번의 실행에서 여러 다른 URL을 동시에 시나리오처럼 부르기
- 수천~수만 번 규모의 분산 부하 테스트
- 측정 결과를 외부 수집 서버로 전송하기

## 4. 정해 둘 것
1. **시간을 재는 범위**: 각 요청의 HTTP 전송 시작 직전부터 응답 바이트를 끝까지 수신한 시점까지(단위: 초 `seconds`, 소수점 셋째 자리 반올림 저장 / 화면 표시 소수점 둘째 자리 `1.15s`). 기본 `--timeout`은 `30.0`초.
2. **백분위 계산 방법 (Nearest-Rank)**:
   - 오름차순 정렬된 값 목록 `ordered` (길이 `L`)에서 비율 `share` (`0.50`, `0.95`)의 인덱스는 `min(L - 1, max(0, math.ceil(share * L - 1e-9) - 1))`로 계산한다 (`tools/flow.py`의 `percentile` 함수와 동일).
   - 예: `[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]` (10개) → `p50 = 5`, `p95 = 10`.
3. **기본 저장 폴더 및 설정 파일 위치**:
   - 홈 디렉터리 아래 `~/.tbench/` (`TBENCH_HOME` 환경 변수로 재정의 가능, 테스트 격리에 활용).
   - 측정 이력 자동/기본 저장 폴더: `~/.tbench/history/`
   - 프로필 설정 파일: `~/.tbench/profiles.json`
4. **민감 정보 마스킹 규칙**:
   - 헤더 이름이 `authorization`, `x-api-key`, `api-key`, `token`, `secret` 등을 포함하거나 값에 `sk-[A-Za-z0-9_-]+` 또는 `Bearer ...`가 있으면 저장·로그·화면 출력 시 `***` (또는 `Bearer ***`, `sk-***`)로 마스킹한다.

## 5. VIBE-Q와 비교
- **비교 결과 반영 사항**:
  - `TODO.md`에서 정리한 ①~⑫ 및 끝 부탁 2개가 VIBE-Q의 `R1`~`R14` 요구표 및 숨은 요구 8가지와 1:1로 대응함을 확인했다.
  - VIBE-Q 요구표에 맞춰 `--plain` 옵션(R1), `first call` 메모 표시와 첫 호출 제외 p50 및 `--warmup N`(R6), 실패 4종 분류 `connect`·`timeout`·`http_5xx`·`http_4xx`(R7), 비교 명령 `tbench compare a.json b.json`(R3)의 인터페이스 명칭을 정확히 고정했다.
  - 내가 추가로 구체화한 사항: 테스트 시 사용자의 실제 `~/.tbench`를 오염시키지 않도록 `TBENCH_HOME` 환경 변수 오버라이드와, 프로필 저장 시 `--body-file` 경로를 절대 경로로 변환해 다른 폴더에서 `tbench run <이름>`을 실행해도 파일을 잃어버리지 않게 하는 규칙을 명시했다.
