# tdoc TODO — tmux 21 · 3인 분업 · 50분

이 문서는 [SPEC.md](SPEC.md)의 구현·인수 상태를 기록한다. 2026-10-23 최종 점검에서 **키 없는 전체 테스트 99개 통과**를 재확인했다. `[x]`는 구현 또는 명시한 자동 검증이 완료된 항목이며 실제 OpenAI 평가·수동 시연은 별도로 표시한다.

## 역할·소유권·실행 규칙

| Pane | 역할 | 생성/수정 소유 파일 |
| --- | --- | --- |
| 0 | 지휘자: 계약 확정, 의존성·게이트·종료 판정 | `SPEC.md`, `TODO.md`, 최종 `README.md`, `PROMPTS.md`. 공용 파일 변경 승인·전달 및 선택적 단계 커밋 취합. |
| 1 | Codex: 데이터 모델·색인·검색·공용 CLI | `src/tdoc/schema.py`, `config.py`, `chunker.py`, `store.py`, `embedding.py`, `indexer.py`, `search.py`, `cli.py`, `__init__.py`, `pyproject.toml`, `.gitignore`. 해당 코어 테스트·공용 `tests/conftest.py`. |
| 2 | Claude Code: Textual TUI | `src/tdoc/tui.py`, `tests/test_tui.py`. `app.py`를 별도로 만들지 않고 TDocApp 진입점을 한 파일로 통일. |
| 3 | AGY: QA·평가 | `src/tdoc/llm.py`, `qa.py`, `eval.py`, `questions.yaml`, `tests/test_qa.py`, `tests/test_eval.py`, `tests/test_llm.py`. |
| 4 | 실행 셸: 아래 명령·화면 점검·증거 전달 | 제품 모듈 수정 없음. `runs/`에 검증 로그·평가 출력만 저장. 실패는 해당 파일 소유자에게 전달. |

- 한 파일은 한 Pane만 수정한다. Pane 2/3은 CLI 연결에 필요한 import/호출 계약을 Pane 1에 전달한다. `schema.py`와 `tests/conftest.py`도 직접 동시 수정하지 않는다.
- 초기에는 schema/진입점만 존재했다. 현재 공통 계약과 CLI/TUI/QA/eval이 구현됐으며 아래 검증 결과를 기준으로 상태를 표시한다.
- Pane 4는 `set -o pipefail`로 로그 파이프의 실패를 보존한다. `pytest`가 통과해야 다음 게이트를 열고 실제 모델 호출은 무비용 테스트 뒤 수행한다. API 키 값을 출력·복사·읽기 위한 명령은 사용하지 않는다.
- 모든 명령은 아래 환경 설정 이후 같은 셸에서 실행한다. 다른 작업자가 키/문서/정답표를 바꾸지 않도록 고정한다.

```bash
cd /Users/k5h00/vibe/tdoc
set -o pipefail
export TDOC_LAB=/Users/k5h00/port-aio/aio-01d4-stu/Last3Mon/71
export DOCS="$TDOC_LAB/data-api/data/docs"
export TDOC_LECTURE=/Users/k5h00/port-aio/aio-01d4-stu/Lecture/71
mkdir -p runs
```

## Phase 0 — 계약과 검증 토대 (0~12분)

병행 시작 조건: Pane 0이 SPEC 2.3의 모델/서비스와 파일 소유권을 전달. 공통 계약 이후 Pane 2는 UI stub, Pane 3은 정답표와 Fake QA부터 시작한다.

- [x] **P0.1 / Pane 0·1 — 경로·실행 진입점 확인.** `src/tdoc/__init__.py`, 후속 `src/tdoc/cli.py`, `pyproject.toml`을 확인하고 `tdoc:main`이 실제 main으로 연결되게 한다. 현재 cwd `todc`와 대상 `tdoc`를 혼동하지 않는다. 테스트: `tests/test_cli.py`의 `test_help_without_key`, `test_folder_dispatch`, `test_invalid_arguments`. Pane 4: `uv run pytest -q tests/test_cli.py`, `env -u OPENAI_API_KEY uv run tdoc --help`.
- [x] **P0.2 / Pane 1 — 공용 모델·설정 고정.** `src/tdoc/schema.py`의 기존 Chunk/Hit/QAResult/Protocol 유지, SearchResult/IndexStats 추가. `src/tdoc/config.py`에 root·chunking·공급자별 DB 식별과 유효성 검사를 둔다. 테스트: `tests/test_schema.py`, `tests/test_config.py`에서 root/section/200/fake/openai DB 분리, 잘못된 설정 검사. Pane 4: `uv run pytest -q tests/test_schema.py tests/test_config.py`.
- [x] **P0.3 / Pane 1 — 테스트 비용 차단.** `src/tdoc/embedding.py`의 FakeEmbedding, `tests/conftest.py`의 임시 DB·외부 네트워크 차단을 준비한다. `tests/test_embedding.py`에서 결정성·문서/쿼리 호출 카운터를 검사. `tests/test_security.py`에서 sentinel 키 누출과 import 시 클라이언트 미생성을 검사한다. Pane 4: `env -u OPENAI_API_KEY uv run pytest -q tests/test_embedding.py tests/test_security.py`.
- [x] **P0.4 / Pane 3 — 평가 정답표를 먼저 고정.** `questions.yaml` 생성(24문항, SPEC 2.5 매핑). 모듈 `src/tdoc/eval.py`에 로더/검증부터 작성. 테스트: `tests/test_eval.py::test_reference_questions_preserved`에서 원본 질문·순서·`.md` 경로·24개·8파일 존재를 비교. Pane 4: `uv run pytest -q tests/test_eval.py::test_reference_questions_preserved`.
- [x] **P0.5 / Pane 1 — 저장/의존성 준비.** `pyproject.toml`의 기존 openai/textual/numpy/pyyaml/pytest 의존성을 활용하고 불필요한 재설치를 피한다. headless Textual 테스트가 필요하면 pytest-asyncio만 dev 의존성으로 추가. `.gitignore`에 `.tdoc/`, SQLite journal/WAL/SHM, `runs/`, `.env` 제외. 테스트: `tests/test_security.py::test_generated_artifacts_ignored`. Pane 4: `uv sync`, `uv run pytest -q tests/test_security.py::test_generated_artifacts_ignored`.

**Gate 0:** 모델/서비스 서명 전달 완료, key 없는 help/fake 테스트 통과, 정답표 고정. 완료 전에는 실제 OpenAI 호출을 시작하지 않는다.

## Phase 1 — R1 색인·R2 검색 (12~25분, Pane 1)

- [x] **P1.1 — Markdown 분할.** 생성 `src/tdoc/chunker.py`. section/글자 수 N, 앞머리 보존, 빈 파일, 제목 없음, Unicode, 마지막 잔여 조각, 원문 보존을 구현. 테스트 `tests/test_chunker.py`. Pane 4: `uv run pytest -q tests/test_chunker.py`.
- [x] **P1.2 — SQLite와 증분 색인.** 생성 `src/tdoc/store.py`, `indexer.py`, 수정 `config.py`. SHA-256 비교·파일별 교체·삭제 정리·실패 롤백·재연결 영속성을 구현한다. 테스트 `tests/test_store.py`, `tests/test_indexer.py`: 두 번째 색인 documents 호출 0회, 한 파일 변경 시 입력 청크 제한, 같은 mtime/길이의 내용 변경 검출, 삭제 시 오래된 hit 제거, 공급자 실패 시 이전 파일 유지. Pane 4: `uv run pytest -q tests/test_store.py tests/test_indexer.py`.
- [x] **P1.3 — OpenAI 어댑터.** 수정 `src/tdoc/embedding.py`: 환경변수 지연 읽기, 배치 임베딩, 모델/차원 검증, 요청·청크 카운터. 테스트 `tests/test_embedding.py`, `tests/test_security.py`: SDK mock, 호출 인자, 오류에서 키 누출 없음. Pane 4: `env -u OPENAI_API_KEY uv run pytest -q tests/test_embedding.py tests/test_security.py`.
- [x] **P1.4 — 검색과 출력.** 생성 `src/tdoc/search.py`, 수정 `cli.py`. 코사인·top_k·동점 순서·전체 원문·score 원점수와 표시 분리를 구현한다. 테스트 `tests/test_search.py`, `tests/test_cli.py`: `top-k 5` 5행, K 초과/빈 DB, 0벡터, 차원 오류, root별 격리. Pane 4: `uv run pytest -q tests/test_search.py tests/test_cli.py`.
- [x] **P1.5 — 무비용 프로세스 간 색인/검색 점검.** 위 모듈의 통합 확인, 테스트 근거 `tests/test_indexer.py::test_unchanged_index_has_zero_embedding_calls`, `tests/test_store.py::test_reopen_preserves_vectors`, `tests/test_cli.py::test_search_five_lines`. Pane 4는 다음 명령을 순서대로 실행한다. fake DB가 이미 있으면 첫 실행도 0회일 수 있으며 두 번째 0회와 재사용 동작으로 판정한다.

```bash
uv run tdoc index "$DOCS" --chunking section --provider fake | tee runs/index-fake-1.json
uv run tdoc index "$DOCS" --chunking section --provider fake | tee runs/index-fake-2.json
python3 -c 'import json; d=json.load(open("runs/index-fake-2.json")); assert d["embedded_chunks"] == 0 and d["embedding_calls"] == 0; print("unchanged index: zero calls")'
uv run tdoc search "비밀번호" --root "$DOCS" --top-k 5 --provider fake > runs/search-fake.tsv
python3 -c 'from pathlib import Path; rows=Path("runs/search-fake.tsv").read_text().splitlines(); assert len(rows)==5; assert all(len(row.split("\t"))==4 for row in rows); print("search: five rows, four columns")'
uv run pytest -q tests/test_indexer.py::test_unchanged_index_has_zero_embedding_calls tests/test_store.py::test_reopen_preserves_vectors tests/test_cli.py::test_search_five_lines
```

**Gate 1:** 재색인 0회·영속성·설정별 분리·5행 출력 통과. Pane 1이 `index_folder/search`를 Pane 2/3에 전달한다. 각자 자체 검색 구현을 만들지 않는다.

## Phase 2 — R3 QA·근거 검증 (25~35분, Pane 3)

Phase 0부터 Fake Hit로 구현 가능하며 Gate 1 이후 실제 검색에 연결한다.

- [x] **P2.1 — LLM 교체 경계.** 생성 `src/tdoc/llm.py`: FakeLLM과 OpenAILLM, 기존 `generate(prompt, system_message="")` 유지, gpt-4.1-mini/temperature 0, 키 지연 읽기. 테스트 `tests/test_llm.py`와 sentinel 누출 검사. Pane 4: `env -u OPENAI_API_KEY uv run pytest -q tests/test_llm.py tests/test_security.py`.
- [x] **P2.2 — 점수 분기·프롬프트.** 생성 `src/tdoc/qa.py`. 실제 n개 발췌 번호 부여, 공백 질문 거절, 빈 hits/0.329999에서 LLM 0회, 0.33에서 호출 허용. 발췌에 답이 없는 고득점 상황도 고정 거절. 테스트 `tests/test_qa.py`의 경계·고득점 미응답 시나리오. Pane 4: `uv run pytest -q tests/test_qa.py -k 'threshold or empty or not_found'`.
- [x] **P2.3 — 후검사와 실제 cited.** 수정 `src/tdoc/qa.py`: `[0]`, `[n+1]`, 무인용, 빈 답, 유효/무효 혼합 답은 폐기, 유효 중복은 source 중복 제거. SPEC 2.4의 어휘 겹침/숫자 출처 검사도 적용. 테스트 `tests/test_qa.py`에서 `5` vs `25`, 질문에만 있는 숫자, 겹침 0.3 경계, 거절 시 cited_sources 빈 배열을 검사. Pane 4: `uv run pytest -q tests/test_qa.py`.
- [x] **P2.4 — ask 연결 / Pane 1.** 수정 `src/tdoc/cli.py`만 Pane 1이 수행. Pane 3의 answer_question을 호출하고 답/근거/실패 종료 코드를 연결한다. 테스트 `tests/test_cli.py`에 ask CLI·인용 번호 일치·누락 DB 사례를 추가. Pane 4: `uv run pytest -q tests/test_cli.py tests/test_qa.py`, `uv run tdoc ask "비밀번호는 몇 자 이상이어야 하나요?" --root "$DOCS" --provider fake`.

**Gate 2:** LLM 0회 경계·잘못된 인용 거절·수치/어휘 검사·고득점 미응답 통과. Fake CLI 출력은 배선 점검이며 실제 관련도·답 품질 증거는 아니다.

## Phase 3 — R4 Textual 통합 (35~40분, Pane 2)

화면 틀과 Fake 서비스 기반 headless 테스트는 Phase 0부터 병행한다. 이 구간에서 실제 서비스에 연결한다.

- [x] **P3.1 — 화면과 원문 선택.** 생성 `src/tdoc/tui.py`: TDocApp, 문서/청크/설정 헤더, 질문 Input, top_k, 답변, 근거 목록, 스크롤 가능한 원문. 테스트 `tests/test_tui.py`에서 질문 Enter→같은 번호/파일/원문 선택, 길고 여러 줄인 청크 끝까지 보존. Pane 4: `uv run pytest -q tests/test_tui.py -k 'submit or evidence or source'`.
- [x] **P3.2 — 워커·상태·종료.** 수정 `src/tdoc/tui.py`, 테스트 `tests/test_tui.py`에 지연된 Fake 서비스·예외·오래된 결과 무시·종료 중 콜백을 추가. DB는 워커별 연결, UI 갱신은 메인 루프로 전달. Pane 4: `uv run pytest -q tests/test_tui.py`.
- [x] **P3.3 — 폴더 실행 연결 / Pane 1.** 수정 `src/tdoc/cli.py`, `__init__.py`에서 폴더 인자를 TDocApp으로 라우팅. 테스트 `tests/test_cli.py::test_folder_dispatch`. Pane 4: `uv run pytest -q tests/test_cli.py::test_folder_dispatch`, 폴더 라우팅과 TUI 동작은 headless 테스트로 확인했다. 아래 터미널 수동 점검은 아직 완료 증거가 없다.

Pane 4 화면 체크: 시작 색인 중 로딩 → 질문 입력 → 답·근거 표시 → 방향키/Enter 선택 → 원문 스크롤 → top_k 변경 → 새 질문 → 종료. 지연 Fake 테스트 중에도 UI 이벤트가 처리되어야 한다. 실패 후 앱을 재실행하지 않고 재입력 가능해야 한다.

**Gate 3:** TUI가 코어와 같은 hits/번호를 사용하고 원문을 자르지 않으며, 워커 실행 중 입력·종료 이벤트를 처리한다.

## Phase 4 — R5 평가·두 설정 비교 (40~45분, Pane 3)

Gate 1 이후 QA/TUI와 독립적으로 조기 착수 가능하다. 첫 정답표는 Phase 0에서 고정한 것을 사용한다.

- [x] **P4.1 — 평가 러너·리포트.** 수정 `src/tdoc/eval.py`, `questions.yaml`은 검증된 정답 변경 없이 유지한다. doc@1·무결성 해시·문항별 오답·빈 결과·LLM 0회를 구현. 테스트 `tests/test_eval.py`: `3/4=75.0%`, 모든 문항 분모 유지, 정답 파일 누락 오류, 두 설정 DB 분리/같은 질문 해시. Pane 4: `uv run pytest -q tests/test_eval.py`.
- [x] **P4.2 — eval CLI / Pane 1.** 수정 `src/tdoc/cli.py`, 검증은 `tests/test_cli.py`, `tests/test_eval.py` 및 실제 Fake eval CLI 두 실행으로 수행했다. Pane 4: `uv run pytest -q tests/test_cli.py tests/test_eval.py`, `uv run tdoc eval questions.yaml --root "$DOCS" --chunking section --provider fake`, 같은 명령 `--chunking 200 --provider fake`. fake 결과에는 provider를 명시하고 실제 모델과 비교하지 않는다.
- [ ] **P4.3 — 실제 모델 24문항 비교 / Pane 4.** 구현 `embedding.py/indexer.py/search.py/eval.py`의 통합 검증. 테스트 근거 `tests/test_eval.py`, `tests/test_config.py`. 키는 기존 환경을 상속하며 값은 표시하지 않는다. `index` 뒤 eval의 재색인이 불변 파일을 다시 임베딩하지 않아야 한다.

```bash
uv run tdoc index "$DOCS" --chunking section | tee runs/index-openai-section-1.json
uv run tdoc index "$DOCS" --chunking section | tee runs/index-openai-section-2.json
python3 -c 'import json; d=json.load(open("runs/index-openai-section-2.json")); assert d["embedding_calls"]==0 and d["embedded_chunks"]==0; print("OpenAI reindex: zero calls")'
uv run tdoc eval questions.yaml --root "$DOCS" --chunking section | tee runs/eval-section.txt
uv run tdoc eval questions.yaml --root "$DOCS" --chunking 200 | tee runs/eval-200.txt
```

확인: 각 리포트 분모 24·설정별 DB 경로 다름·질문셋/문서 집합 해시 같음·모델 같음·정답 수/비율 일치·문항별 기대/실제 있음. section보다 200이 나쁘더라도 그대로 기록한다. 키가 없거나 서비스 오류가 나면 무비용 검증과 실제 평가 미완료를 구분해 보고한다.

**Gate 4:** Fake 두 설정의 동일 조건 비교는 통과(9/24, 10/24). 실제 OpenAI 비교 P4.3은 미실시이므로 실모델 인수 게이트는 미완료다.

## Phase 5 — 통합·증거·발표 (45~50분)

- [x] **P5.1 / Pane 4·각 소유자 — 전체 무비용 회귀.** 모듈 `src/tdoc/*.py`, 테스트 `tests/` 전체. Pane 4: `env -u OPENAI_API_KEY uv run pytest -q | tee runs/pytest.txt`. 통과 여부·테스트 수·실패를 기록. 실패는 파일 소유자가 수정한 뒤 관련 테스트를 다시 실행한다. 변경 없이 통과한 테스트를 반복 실행하며 시간을 쓰지 않는다.
- [ ] **P5.2 / Pane 4·Pane 3 — 실제 QA 시연.** `src/tdoc/qa.py`, `llm.py`, `search.py` 확인; 사전 테스트 `tests/test_qa.py` 통과 후 아래 명령 실행. 답의 수치·각 인용을 원문과 대조하고 근거 없는 질문은 고정 거절인지 확인. 한 실제 질문의 저점수 여부만으로 호출 0회를 추정하지 않고 Fake 호출 카운터 테스트를 근거로 삼는다.

```bash
uv run tdoc search "비밀번호는 몇 자 이상이어야 하나요?" --root "$DOCS" --top-k 5
uv run tdoc ask "비밀번호는 몇 자 이상이어야 하나요?" --root "$DOCS" --min-score 0.33
uv run tdoc ask "오늘 점심 메뉴를 추천해 주세요" --root "$DOCS" --min-score 0.33
uv run tdoc "$DOCS" --chunking section
```

- [ ] **P5.3 / Pane 4·Pane 2 — 교안 폴더 시연.** `src/tdoc/tui.py`의 별도 root 색인 확인, 테스트 근거 `tests/test_config.py`·`tests/test_tui.py`. Pane 4: `uv run tdoc "$TDOC_LECTURE" --chunking section`. “메모리 저장소는 언제 지워지나요?” 입력 후 근거 원문 선택. 교안 색인은 규정 평가와 별도 DB이고 그 비용/시간은 문서 수에 비례한다. 50분 종료 전 시연을 완료할 여유가 없으면 해당 항목은 미완료로 기록한다.
- [x] **P5.4 / Pane 0 — 인수 문서.** 생성/수정 `README.md`, `PROMPTS.md`, `TODO.md`. 관련 모듈은 전체, 근거 테스트는 P5.1 전체 결과. README에 실행 명령·DB 위치·고정 거절 문구·실측 비교·미완료를 적는다. PROMPTS에는 실제 사용한 요청문/효과/실패와 SPEC 비교를 적고 API 키는 포함하지 않는다. 문서 전용 작업이라 추가 테스트 파일을 만들지 않는다. Pane 4: `git diff --check`, `git status --short`, `git diff --stat`.
- [x] **P5.5 / Pane 0 → Pane 1 위임 — 최종 판정/커밋.** R1~R5를 아래 인수표와 대조한다. 코드/테스트 파일 없음(판정 작업), 검증 근거는 P5.1~4. Pane 4: `git diff --check`, `git status --short`. 이번 사용자 요청에서 전체 산출물의 `git add .`와 커밋을 명시적으로 승인했다. ignored 비밀/DB/로그 제외와 staged diff를 확인한 뒤 `git add .` 및 `git commit -m "feat: complete tdoc RAG TUI with 3-agent orchestration"`를 실행한다. 실제 모델/수동 인수 미완료는 문서에 보존한다.

## 최종 인수표와 증거

| 요구 | 완료 판정에 필요한 증거 | 결과 |
| --- | --- | --- |
| R1 | 불변 재색인 API 0회, 한 파일 변경 입력 제한, 삭제 정리, 재연결 후 벡터 보존, 설정 DB 분리 | [x] 구현·자동검증 완료 |
| R2 | Fake 코사인/순위 테스트, 5줄·4컬럼 CLI 출력, 실제 파일/섹션 확인 | [x] 구현·자동검증 완료 |
| R3 | 0.329999/0.33 경계 호출 수, 잘못된 인용/숫자/겹침/고득점 미응답 거절, 실제 답-원문 대조 | [ ] 자동검증 완료; 실제 모델 답-원문 시연 미실시 |
| R4 | headless 테스트 통과, 워커 중 이벤트 처리, 실제 화면에서 근거 선택→원문 전체 | [ ] headless 검증 완료; 터미널 수동 시연 미실시 |
| R5 | 원본 24문항 보존, section/200 실제 doc@1, 서로 다른 DB와 같은 평가 조건 | [ ] Fake 비교 완료; 실제 모델 비교 미실시 |
| 공통 | 키 없는 전체 pytest, 외부 네트워크 0회, sentinel 비밀 누출 없음, git diff --check | [x] 99개 테스트·비밀 누출/ignore·diff 검증 완료 |

검증 로그는 `runs/`에 두되 stdout/stderr에 비밀값을 포함하지 않는다. 최종 보고는 “통과한 항목·실측 숫자·남은 항목”을 구분한다. Gate 실패가 남으면 50분 종료 자체를 완료 근거로 사용하지 않는다.

## 최종 점검 기록 (2026-10-23)

- `env -u OPENAI_API_KEY uv run pytest -q`: **99 passed in 2.90s** (`runs/pytest-final.txt`).
- 규정 8파일·section 33청크. 불변 재색인 `embedding_calls=0`, `embedded_chunks=0` (`runs/index-fake-2.json`).
- Fake eval: section **9/24 (37.5%)**, 200자 **10/24 (41.7%)**. 동일 질문/문서 해시·서로 다른 DB를 확인 (`runs/eval-fake-section.json`, `runs/eval-fake-200.json`).
- Fake ask CLI 실행 성공. 기본 기준에서 최고 점수 0.1606으로 고정 거절을 반환. 인용 성공/거절 경계는 QA 단위 테스트로 검증.
- TUI 8개 headless 테스트로 입력·원문 전체·top_k·워커·실패 복구·종료를 확인. 대화형 터미널 화면 시연과는 구별한다.
- README/PROMPTS 작성 완료. Claude/AGY 개별 요청문 원문은 확보하지 못해 실제 역할/산출물과 확인 가능한 Codex 사용자 요청만 기록했다.
- 미실시: **P4.3 실제 모델 평가, P5.2 실제 모델 QA 시연, P5.3 교안 폴더 수동 시연**. 이번 인수 문서 작업에서 유료 API 호출을 추가하지 않았다.
- P5.5: 사용자 승인 메시지로 최종 산출물 커밋. staged 파일 목록·비밀값 형태·ignore 규칙·diff 공백 검사를 통과했으며 실제 모델 인수의 미완료 상태도 함께 기록한다.
