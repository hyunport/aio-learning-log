# tops SPEC

## 1. 요구 사항 (14개)

| 번호 | 요구 | 요청서의 말 | 확인 방법 | 50분 |
| --- | --- | --- | --- | --- |
| R1 | `tops status`: `my-ops-facts`를 불러 영역 여섯의 **색은 `health` 그대로**, 숫자는 브리핑 표의 꼴(×100 · 두 자리)로, 다시 세지 않음 | ① · ② | 일곱 줄 출력. 사실 파일의 `health.cost`를 `green`으로 바꿔 주면 🟢 (tops가 판정하지 않음) | 꼭 |
| R2 | `--from` · `--to`를 `my-ops-facts`에 그대로 넘김 | ③ | `--from 2026-10-19 --to 2026-10-23` → 🟡 runs `error rate 0% … unanswered 5.5%` | 꼭 |
| R3 | 명령 `status` · `ask` · `brief` · `eval` · `audit` · `tools` · `ui`, 종료 코드 0 됨 · 1 못 읽음 · 2 쓰는 법 · **4 빨강 · 평가 실패** | ⑫ | `status`(🔴) → 4, 모르는 옵션 → 2, n8n 주소 없음 → 2 | 꼭 |
| R4 | `tops ask "질문"`: `my-ops-ask`로 보내 `[영역 · 라우터]`, 거절이면 `refused (이유)`, 아니면 `numbers ✔/✘`와 답 | ④ | "DLQ 1번 다시 돌려 줘" → `[action · keyword] refused (read_only)` | 꼭 |
| R5 | **읽기만**: 부를 수 있는 주소를 목록으로 정하고 그 밖은 막음 (재처리 · 리셋 · 예산 · 고장 스위치 주소를 부르지 않음) | ⑤ | 테스트: `/dlq/update` · `/ops-reset`을 부르려 하면 오류, 가짜 서버에 그런 요청이 0건 | 꼭 |
| R6 | `tops brief`: `my-ops-brief`의 `markdown`을 그대로 | ⑥ | `\| DLQ \| 🔴 \| 3건 (parked 2) \|` 줄이 보임 | 꼭 |
| R7 | 출처가 멈춘 영역은 `null` → 숫자 칸 "응답 없음" · 색 `unknown`(⚪) · `sources_down` 줄. **0으로 보이지 않음** | ⑦ | Lab 01 과제 2의 응답(`cost: null`) → `⚪ cost  source not answering` | 꼭 |
| R8 | `tops tools`: 지난 도구를 **명령으로** 불러(`tlog slo --json` · `tcheck`) 결과 한 줄, 없으면 "설치되지 않음" (복사해 오지 않음) | ⑧ | `tlog slo: breaches error_rate, unanswered_rate (357 runs)`, 없는 도구 → 오류 없이 한 줄 | 나중 |
| R9 | `tops eval 파일 [--min-score]`: `my-ops-eval`로 보내 `8/8 · score 1 · gate pass`, 틀린 질문 목록, **gate fail이면 종료 코드 4**, 빈 목록 → 2 | ⑨ · ⑫ | 골든 8 → 0, 틀린 기대 하나 → 4 (`✘ … area_ok`) | 나중 |
| R10 | `tops audit`: 데이터 API `POST /audit/list`의 질문 · 영역 · 라우터 · 거절 이유 | ⑩ | Lab 02 과제 2 뒤 → `3 question(s)`, `refused read_only` | 나중 |
| R11 | `tops ui`: 위 한 줄(전체 · 기간), 탭(영역 · 브리핑 · 질문하기 · 감사 · 도구), `[r]` 새로고침 · `[?]` 질문하기 · `[q]` 끝 | ⑪ | `run_test`: 영역 6줄, `?` → 질문 입력 → 거절이 보임 | 꼭 |
| R12 | 탭 하나가 못 읽어도 다른 탭은 동작 (그 탭에 "not available") | ⑪ · 끝 | 사실을 파일로 주고 n8n 없이 `ui` → 영역 6줄, 질문하기 · 감사는 "not available" | 꼭 |
| R13 | `--json`은 n8n 응답을 **바꾸지 않고**, n8n 주소는 `--n8n` 또는 `$TOPS_N8N`, 사실은 `--file`로도 | ⑫ | `status --json`이 사실 사본과 똑같음 | 꼭 |
| R14 | 테스트는 n8n · 데이터 API 없이: n8n 응답 사본 + 가짜 서버, n8n이 꺼지면 종료 코드 1 (죽지 않음) | 끝 | `uv run pytest -q`가 10초 안, 꺼진 주소 → `cannot read` · 1 | 꼭 |

## 2. 숨은 요구
- **판정은 n8n 한 곳**: tops 코드에 기준값(0.01 · 0.8 · parked > 0 등)이 없음.
- **읽기만(Read-Only)**: "조심"이 아니라 허용된 주소 목록(`READ_ONLY`)을 검사해 목록 밖 호출 차단.
- **`null`(모름)과 0(없었음)의 구분**: `cost: null`일 때 0이 아닌 `source not answering` 표시.
- **계층 분리**: `client.py`(통신) · `view.py`(표현) · `cli.py`/`app.py`(명령/TUI).
- **지난 도구 연동**: 코드를 복사하지 않고 서브프로세스 명령 실행으로 결과 활용.
- **HTTP 오류 바디 파싱**: 400/500 에러의 `{"error"}` 메시지를 추출하여 표시.

## 3. 범위 밖 (하지 않을 것)
- 상태 변경 작업(재처리, 릴리스 전환, 예산 리셋 등).
- tops 내부에서 독자적인 상태 메트릭 재계산.
- LLM API 직접 호출(질문 답변은 n8n `my-ops-ask` 워크플로우에 위임).

## 4. 정해 둘 것
- **허용 주소 (`READ_ONLY`)**:
  - `/webhook/my-ops-facts`
  - `/webhook/my-ops-ask`
  - `/webhook/my-ops-brief`
  - `/webhook/my-ops-eval`
  - `/audit/list`
- **종료 코드 (Exit Codes)**:
  - `0`: 정상 완료 (OK)
  - `1`: n8n/API 읽기 실패 (`cannot read`)
  - `2`: 사용법 오류 / 잘못된 옵션 / 빈 eval 목록
  - `4`: 전체 상태 `red` or eval 게이트 실패 (`gate fail`)
- **n8n 주소 우선순위**:
  - `--file` (파일 지정 시 n8n 호출 건너뜀) > `--n8n` CLI 옵션 > `$TOPS_N8N` 환경변수
