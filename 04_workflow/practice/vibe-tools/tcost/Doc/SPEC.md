# tcost SPEC

## 1. 요구 (확인할 수 있게)

| 번호 | 요구 | 요청의 어느 말 | 확인 방법 | 꼭 · 나중 |
| --- | --- | --- | --- | --- |
| R1 | `tcost count <파일>`: 토큰 수와 모델마다 1회 · 1,000회 비용 표 | ① | 입력 1,000토큰 · `gpt-4.1-mini` → 1회 `$0.0004` · 1,000회 `$0.40` | 꼭 |
| R2 | `--out N`: 출력 토큰을 가정해 비용에 더함 | ② | 입력 1,000 · `--out 100` · `gpt-4.1-mini` → `$0.00056` | 꼭 |
| R3 | 단가는 파일(`checked` 날짜 · `source` · `models`), `--prices`로 교체, 30일 초과 또는 날짜 없음 알림 | ③ | 확인 날짜를 45일 전으로 설정 → 알림 출력, `checked` 날짜 없는 단가표 → 알림 출력 | 꼭 |
| R4 | `tcost workflow <파일>`: LLM 단계마다 노드 · 모델 · 고정 지시문 토큰 · 출력 상한 표시 | ④ | `baseline-cost.json`의 `Answer`는 1,000토큰 초과(`1670`), `lab02-example1-lean.json`의 `Answer`는 200토큰 미만(`75`) | 나중 |
| R5 | `tcost usage <폴더>`: 보고서의 `usage.by_step`을 모아 요청 · 호출 · 토큰 · 비용, 모델별 · 사람별 · 시간대별 집계, 없는 것은 `skipped` | ⑤ | 결과 셋(하나는 400 또는 `by_step` 없음) → 요청 2 · `skipped 1` | 꼭 |
| R6 | `--per-day N --days D`: 평균(요청당) × N × D = 한 달 예상 비용 | ⑥ | 요청 2 · 합계 `$0.0007442` · `--per-day 1000` · `--days 22` → `$8.1862` | 꼭 |
| R7 | `tcost compare <파일> --model a --model b`: 두 모델 비용 나란히, 몇 % 더 싼지 출력 | ⑦ | `gpt-4.1-mini` vs `gpt-5.4-nano` → `"... % cheaper than gpt-4.1-mini"` | 나중 |
| R8 | TUI: `Prompts` · `Usage` · `Compare` 세 탭, 시간대별 막대(`▁▂▃▄▅▆▇█`), `[r]` 다시 읽기 (`tcost <폴더> [폴더 ...]`) | ⑧ | `tcost reference runs` 실행 시 세 탭에 프롬프트·사용량·비교 데이터가 채워짐 | 꼭 |
| R9 | `tcost budget <달러> <파일>`: 예산 안에서 모델마다 하루 호출 가능 횟수 계산 | ⑨ | `$1.0` 예산에서 `gpt-5.4-nano` 호출 가능 횟수가 `gpt-4.1-mini`보다 많음 | 나중 |
| R10 | `--json`, `--max-usd X`: 1회 비용이 `X`를 넘으면 종료 코드 1, 실행·입력 오류는 종료 코드 2 | ⑩ | 긴 글 `--out 200 --max-usd 0.0002` → 종료 코드 1, 파싱 가능한 JSON 출력 | 나중 |
| R11 | 폴더 입력 시 `.txt`·`.prompt`는 글, `nodes`·`connections`는 워크플로우, `results`는 보고서로 나누고 나머지(`.md` 문서·테스트 케이스 JSON 등)는 `skipped` | ⑪ | `cases/lab01.json`, `README.md` → `skipped`로 분류 | 나중 |
| R12 | 단가표에 없는 모델을 지정하면 0원으로 계산하지 않고 알려진 모델 목록과 함께 오류(종료 코드 2) | ⑫ | `--model gpt-4.1-nano` → 종료 코드 2 · 오류 메시지에 `gpt-5.4-nano` 포함 | 나중 |
| R13 | OpenAI를 부르지 않음: 토큰은 로컬(`tiktoken`)에서 계산하고 테스트도 네트워크 호출 없이 동작 | 끝 | 코드 및 테스트에 OpenAI API 키·네트워크 호출 없음 | 꼭 |
| R14 | `uv tool install`로 설치해 어느 폴더에서나 `tcost` 실행, 패키지 기본 단가 파일 포함 | 첫 문단 | `/tmp`에서 `tcost --help` 및 `tcost count` 동작, `uv tool list`에 `tcost` 표시 | 꼭 |

## 2. 숨은 요구

- 비용 식과 반올림은 75일차 데이터 API 계약과 동일하게 `(in_tokens × input + out_tokens × output) / 1,000,000`을 소수 8자리에서 반올림한다 (`round(val, 8)`).
- 한 달 예상 비용의 평균 분모는 호출 수(`calls`)가 아니라 **요청 수(`requests`)**로 나눈다 (`(cost_usd / requests) * per_day * days`).
- 단가 만료 검사 함수는 기준 날짜(`today`)를 인자로 받을 수 있게 하여 언제 테스트하든 결과가 같게 한다.
- 워크플로우 분석(`workflow`)에서는 실행 때 동적으로 붙는 질문·FAQ를 제외한 **고정 지시문(system prompt)**만 센다는 점을 명시한다.
- 엔진(단가·토큰·워크플로우·사용량 집계)과 화면(Textual TUI)을 분리해 CLI·`--json`·단위 테스트가 화면 없이 동작하게 한다.
- `pyproject.toml`에 스크립트 진입점(`tcost = "tcost.cli:main"`)과 패키지 내 기본 `prices.json`을 포함해 다른 폴더에서 실행해도 기본 단가표를 찾게 한다.

## 3. 범위 밖 (하지 않을 것)

- OpenAI 사용량/청구 API를 호출해 실제 청구액 가져오기
- 프롬프트 캐시 입력 단가 별도 계산, 다중 통화(KRW 등) 환율 변환
- n8n 워크플로우를 직접 실행하거나 수정하기

## 4. 정해 둘 것

- **단가 파일 모양 · 위치**: 패키지 내부 기본 파일 `src/tcost/prices.json` (`currency: "USD"`, `unit: "per 1M tokens"`, `checked: "2026-10-28"`, `source: "OpenAI pricing docs"`, `models: {"gpt-4.1-mini": {"input": 0.40, "output": 1.60}, "gpt-5.4-nano": {"input": 0.20, "output": 1.25}}`). `--prices <경로>`로 교체 가능.
- **반올림**: 개별·합계 비용 계산은 소수 8자리 반올림(`round(x, 8)`).
- **평균의 분모**: `usage` 집계에서 `usage.by_step`이 비어 있지 않은 유효 응답 건수(`requests`).
- **출력 가정 기본값**: `--out` 기본값은 `0`, `--days` 기본값은 `22`.
- **종료 코드**: 정상 `0`, `--max-usd` 비용 상한 초과 `1`, 잘못된 인자·파일 없음·단가표에 없는 모델 등 오류 `2`.

## VIBE-Q와 비교

초안의 할 일 목록을 VIBE-Q의 요구사항 표(R1~R14) 및 숨은 요구와 대조하여 소수 8자리 반올림, 요청 수 기준 평균, `today` 주입을 통한 날짜 테스트, 패키지 내 `prices.json` 포함, 종료 코드(0·1·2) 규칙을 모두 반영했다.
