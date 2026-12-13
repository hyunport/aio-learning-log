# tcheck IMP-PLAN

## 엔진 1단계 · 읽기 · 스키마 · 코드 · n8n과 같은 판정 (R1 · R2 · R3 · R4 · R12 · R13)
- [x] load.py: `read_rows(path)` — CSV(첫 줄 헤더), JSON 리스트, `{"items": [...]}`, 요청 파일(`{"schema", "batch", "csv" | "items"}`) 지원
- [x] load.py: `read_schema(name, url, file_path)` — API `GET /schemas/<name>` 또는 `--schema-file`
- [x] checks.py: `check(rows, schema, batch)` — fields를 돌며 타입마다 판정, 키 중복, 줄 번호 1부터 시작
- [x] checks.py: JavaScript 일치 규칙 적용 (re.ASCII, datetime 유효일자, 빈 선택 필드 스킵, Half-up 반올림)
- [x] cli.py: `tcheck check FILE [--schema] [--url] [--schema-file]` — 요약 및 줄별 오류 출력, 종료 코드 0(성공) · 1(읽기 실패) · 2(인자 오류)
- [x] tests: 직원(4/9 통과), 접수 건(2/9 통과), FAQ B-3(5/6 통과) n8n 사본과 동일 판정 검증 및 가짜 API 서버 fixture
- 확인: `uv run pytest -q`, `uv run tcheck check tests/data/employees.csv --schema-file tests/data/schemas/employee.json`

## 엔진 2단계 · JSON · 내보내기 · 게이트 (R5 · R6 · R7)
- [x] cli.py: `--json` 출력 구현 (`{schema, batch, total, valid, invalid, rows, codes}`)
- [x] checks.py / cli.py: `--out` 깨끗한 줄 저장, `--rejects` 나쁜 줄에 `errors` 컬럼 추가하여 저장
- [x] cli.py: `tcheck gate FILE [--max-invalid 0.3]` 구현 — 나쁜 줄 비율이 기준을 넘으면 종료 코드 4, 같거나 작으면 0
- [x] tests: test_cli.py (JSON 포맷, 분리 파일 생성, 게이트 종료 코드 4/0)
- 확인: `uv run pytest -q`, `uv run tcheck gate tests/data/employees.csv --schema-file tests/data/schemas/employee.json; echo $?`

## TUI 1단계 · 탭 · 거르기 · 내보내기 (R11)
- [x] app.py: Textual 앱 구현 (상단 요약 박스, [Problem rows], [By code], [Clean rows] 탭)
- [x] app.py: 키 바인딩 (`[/]` 필터 입력, `[Esc]` 필터 해제 및 테이블 포커스 복귀, `[e]` 깨끗한 줄 내보내기, `[q]` 종료)
- [x] app.py: `/` 입력 시 검색창에 `/`가 입력되는 버그 방지 및 모달 닫힘 시 포커스 제어
- [x] cli.py: `tcheck ui FILE [--schema] [--url] [--schema-file]` 명령 연결
- [x] tests: test_app.py Textual `run_test` 자동화 테스트
- 확인: `uv run pytest -q`

## 설치 (R14)
- [x] pyproject.toml: `[project.scripts] tcheck = "tcheck.cli:main"` 확인
- [x] `uv tool install --editable .`
- [x] `/tmp` 등 다른 디렉터리에서 `tcheck --help` 및 실행 확인
- 확인: `which tcheck`, `cd /tmp && tcheck --help`

## 엔진 3단계 · 내용 규칙 · 고침 목록 · 품질 기록 (R8 · R9 · R10)
- [x] checks.py: `--content <field>` Lab 01 내용 규칙 (`pii`, `external_link`)
- [x] checks.py / cli.py: `--fix` 사람용 고침 목록(`fix_list`, `message`)
- [x] load.py / cli.py: `--log` API `POST /quality-log` 품질 기록 전송
- [x] tests: 내용 규칙, 고침 목록, 품질 기록 테스트
- 확인: `uv run pytest -q`
