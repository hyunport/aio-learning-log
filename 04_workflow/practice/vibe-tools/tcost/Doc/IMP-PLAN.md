# tcost IMP-PLAN

## 엔진 1단계 · 단가와 토큰 (R1 · R2 · R3 · R13)

- [x] `prices.load()`: 기본 패키지 `prices.json` 및 `--prices` 파일 로드 (`checked`, `source`, `models`)
- [x] `prices.cost(model, in_tokens, out_tokens)`: `(in × input + out × output) / 1,000,000`, 소수 8자리 반올림
- [x] `prices.warning(prices, today)`: 확인일 30일 경과 또는 `checked` 날짜 없음 알림
- [x] `tokens.count(text)`: 로컬 `tiktoken` (`o200k_base`) 기반 토큰 수 계산 (OpenAI 호출 없음)
- [x] `cli`: `tcost count <파일> [--out N] [--model M] [--prices P]`
- [x] `tests`: 1,000토큰 `$0.0004` · `--out 100` `$0.00056` · 45일 경과 및 날짜 없음 경고 테스트
- 확인: `uv run pytest -q`, `uv run tcost count <파일> --out 100`

## 엔진 2단계 · 보고서 모으기 · 한 달 예상 (R5 · R6)

- [x] `usage.collect_usage()`: `runs/*.json` 보고서에서 `usage.by_step` 집계, 누락·400·빈 항목은 `skipped`로 카운트
- [x] 모델별(`by_model`) · 사람별(`by_user`) · 파일명 시각 기준 시간대별(`by_hour`) 합계 및 요청당 평균 계산
- [x] `--per-day N --days D`: 요청당 평균 × N × D (기본 22일) 한 달 예상 비용 계산
- [x] `cli`: `tcost usage <경로...> [--per-day N] [--days D]`
- [x] `tests`: 결과 3개(1개 400) → 요청 2 · `skipped 1`, `$0.0007442` · 1,000건 · 22일 → `$8.1862`
- 확인: `uv run pytest -q`, `uv run tcost usage <runs폴더> --per-day 1000`

## TUI 1단계 · 탭 셋과 시간대 막대 (R8)

- [x] Textual 앱(`tcost <경로...>`): `Prompts` · `Usage` · `Compare` 세 탭 구성
- [x] `Prompts` 탭: 글 파일 및 워크플로우 LLM 단계별 토큰 수와 모델별 1,000회 비용 표
- [x] `Usage` 탭: 보고서 요약·월 예상 비용·모델별·사용자별·시간대별 막대(`▁▂▃▄▅▆▇█`) 표시
- [x] `Compare` 탭: 두 모델 비용 비교 및 절감률 표시, `[r]` 새로고침 · `[q]` 종료
- [x] `tests`: Textual headless pilot으로 세 탭 렌더링 및 `[r]` 리로드 검증
- 확인: `uv run pytest -q`, `uv run tcost <reference> <runs>`

## 설치 (R14)

- [x] `pyproject.toml`에 `tcost = "tcost.cli:main"` 및 wheel 패키지 내 `prices.json` 포함 설정
- [x] `uv tool install --editable .` 설치 후 `/tmp` 등 다른 폴더에서 `tcost --help` 및 실행 확인

## 엔진 3단계 · 워크플로우 · 비교 · 모르는 모델 (R4 · R7 · R12)

- [x] `workflow.inspect_workflow()`: n8n 워크플로우 LLM 단계별 노드 이름·모델·고정 지시문(system) 토큰 수·출력 상한(`max_completion_tokens`) 추출 및 고정 지시문 안내 표시
- [x] `tcost compare <파일> --model a --model b [--out N]`: 두 모델 나란히 비교 및 `"… % cheaper than …"` 출력
- [x] 단가표에 없는 모델(`gpt-4.1-nano` 등) 입력 시 0원으로 계산하지 않고 알려진 모델 목록과 함께 오류(종료 코드 2)
- [x] `tests`: `baseline-cost.json`(`Answer` > 1000 토큰) vs `lab02-example1-lean.json`(`Answer` < 200 토큰), `compare` 절감률, 미등록 모델 종료 코드 2 검증

## 엔진 4단계 · 예산 · 다른 프로그램 · 폴더 분류 (R9 · R10 · R11)

- [x] `tcost budget <달러> <파일> [--out N]`: 하루 예산으로 모델별 호출 가능 횟수 계산
- [x] `--json` 출력 및 `--max-usd X` 초과 시 종료 코드 1, 일반 오류 종료 코드 2 지원
- [x] 폴더 자동 분류: `.txt`·`.prompt`(글), `nodes`·`connections`(워크플로우), `results`(보고서), 그 외 `.md`·`cases/*.json` 등은 `skipped`
- [x] `tests`: 예산 호출 수 비교, `--max-usd` 종료 코드 1, `--json` 파싱, 폴더 분류(`cases/lab01.json` skipped) 검증
