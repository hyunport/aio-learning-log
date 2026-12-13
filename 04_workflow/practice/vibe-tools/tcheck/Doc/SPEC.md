# tcheck SPEC

## 1. 요구 사항 (확인할 수 있게, R1~R14)

| 번호 | 요구 | 요청서의 말 | 확인 방법 | 50분 |
| --- | --- | --- | --- | --- |
| R1 | `.csv`(첫 줄 열 이름) · JSON 목록 · `{"items": [...]}` · 오늘 요청 파일(`{"schema", "batch", "csv" \| "items"}`) 읽기 | ① | `employees-new.json`(CSV가 든 요청) · CSV 파일 · `tickets-new.json` 모두 9줄 | 꼭 |
| R2 | 스키마는 데이터 API `GET /schemas/<name>` 또는 `--schema-file`, 필드 이름을 코드에 하드코딩하지 않고 `fields`를 돌며 타입마다 판정 | ② | `--schema employee` · `ticket` · `faq` 모두 같은 검사 로직으로 판정, 없는 스키마는 종료 코드 1 | 꼭 |
| R3 | 줄마다 AGENTS.md 3절 코드 (`missing:` · `too_long:` · `too_short:` · `not_allowed:` · `bad_format:` · `too_few:` · `too_many:` · `duplicate_in_batch`), 줄 번호 1부터 | ③ | 직원 3 · 4 · 5 · 6 · 8째 줄의 코드 확인 | 꼭 |
| R4 | 같은 배치면 n8n `my-check`와 같은 판정 (공백=빈 값, 선택 칸 비면 통과, 실제 날짜, 정규식은 ASCII JS 호환) | ④ | 직원 · 접수 건 · FAQ B-3의 `rows` · `codes` · `valid`가 `my-check` 응답과 100% 일치 | 꼭 |
| R5 | `--json`: `my-check`와 같은 모양 `{schema, batch, total, valid, invalid, rows, codes}` 출력 | ⑤ | `tcheck check … --json`과 `call my-check …` 결과 키 및 값 비교 | 꼭 |
| R6 | `--out` 깨끗한 줄 · `--rejects` 나쁜 줄 + `errors` 컬럼 추가 파일 출력 (원래 줄 변경 안 함) | ⑥ | 직원 → 깨끗한 4줄 · 나쁜 5줄 분리 파일 생성 | 꼭 |
| R7 | `tcheck gate --max-invalid 0.3`: 나쁜 줄 비율이 기준을 넘으면 종료 코드 4, 같거나 작으면 0 | ⑦ | 직원(0.5556) → 코드 4, `--max-invalid 0.6` → 0, B-2 기준 0.1 · 비율 0.1 → 0 | 꼭 |
| R8 | `--content answer`: Lab 01 내용 규칙 `pii`(전화번호/메일) 및 `external_link`(호스트 정확히 `intra.example.com`) | ⑧ | B-2 → FAQ-209 `pii`, `faq-edges.json` → FAQ-406 `pii` · FAQ-409 `external_link` | 나중 |
| R9 | `--fix`: 나쁜 줄마다 사람이 읽는 말(`fix_list`, 줄 순서) + `message` (`TK-1: 9줄 중 2줄 통과, 7줄 고칠 것`) | ⑨ | 접수 건 → 일곱 줄, 3째 "priority은(는) low · normal · high 중 하나로" | 나중 |
| R10 | `--log`: 데이터 API `POST /quality-log`에 `my-check`와 같은 한 줄 전송 | ⑩ | `flow.py quality` → `HR-1 employee … score 0.4444` | 나중 |
| R11 | `tcheck ui`: 상단 요약, [Problem rows] · [By code] · [Clean rows] 탭, `[/]` 글자 거르기, `[e]` 깨끗한 줄 내보내기 | ⑪ | `run_test`: 5 · 5 · 4줄 표시, `email` 필터 시 1줄, `e` 누르면 파일 저장 | 꼭 |
| R12 | 테스트는 n8n · 데이터 API 없이: 스키마 · 배치 사본, n8n 결과 사본, 가짜 데이터 API | 끝 | `uv run pytest -q`가 10초 이내 통과, n8n과 동일 판정 검증 | 꼭 |
| R13 | 규칙은 `checks.py` 한 곳, CLI/UI는 호출만. 종료 코드: 0(성공), 1(읽기 실패), 2(사용법 오류), 4(게이트 거절) | ④ · ⑫ | 없는 파일/스키마 → 1, 스키마 누락 → 2, 게이트 거절 → 4 | 꼭 |
| R14 | `uv tool install`로 설치해 어느 폴더에서나 `tcheck` 실행 가능 | 첫 문단 | `cd /tmp && tcheck --help`, `uv tool list`에 `tcheck` 표시 | 꼭 |

## 2. 숨은 요구
- **규칙 집중**: `checks.py` 하나에 모든 검증 로직을 넣고 CLI와 TUI는 이를 호출하기만 함.
- **정규식 ASCII 호환**: Python `re` 모듈의 `\w`, `\d`는 `re.ASCII` 플래그를 적용하여 JavaScript 정규식과 동일하게 처리.
- **날짜 정합성**: 단순 `YYYY-MM-DD` 패턴뿐 아니라 `datetime.date.fromisoformat()`을 통해 실존하는 달력 일자인지 검증 (윤년 2월 29일 통과, 2월 30일 및 13월 거절).
- **공백 및 선택 필드**: 앞뒤 공백 제거 후 빈 문자열은 빈 값으로 간주하며, `required: false` 필드는 비어있을 경우 형식 검사를 수행하지 않음.
- **반올림 규칙**: JavaScript `Math.round`와 동일하게 사사오입(Half Up) 방식 적용 (Python 기본 round는 Banker's Rounding이므로 차이 발생 방지).
- **원본 보존**: 나쁜 줄 파일(`--rejects`) 출력 시 원본 데이터를 임의로 수정하지 않고 맨 뒤에 `errors` 컬럼만 추가.

## 3. 범위 밖 (하지 않을 것)
- LLM 검사 (n8n 워크플로우 전용).
- 데이터 API `/faq/add` 직접 삽입.
- 이미 존재하는 데이터와의 실시간 DB 중복 비교.
- 슬랙/이메일 알림 전송.

## 4. 정해 둘 것
- **판정 규칙**: AGENTS.md 3절 스키마 정의 및 타입별 코드 매핑 준수.
- **기본 게이트 기준**: `--max-invalid` 미지정 시 0.3.
- **종료 코드 매핑**:
  - `0`: 검사 성공 / 게이트 통과
  - `1`: 파일 읽기 실패 / 스키마를 찾을 수 없음
  - `2`: 명령 인자 누락 / 잘못된 옵션 사용법
  - `4`: 배치 게이트 거절 (`invalid / total > max_invalid_ratio`)

## 5. VIBE-Q와 비교
- VIBE-Q의 14개 요구(R1~R14)를 모두 도출하였으며, 50분 집중 목표인 10개(R1~R7, R11~R14)와 집에서 진행할 3개(R8~R10)로 정확히 구분 완료.
