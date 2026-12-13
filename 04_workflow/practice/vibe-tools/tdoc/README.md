# tdoc

Markdown 폴더를 SQLite에 색인하고, 터미널에서 질문·답변·근거 원문을 확인하는 로컬 RAG TUI입니다. 파일이 바뀐 부분만 다시 임베딩하며 색인은 프로세스를 종료해도 남습니다.

## 주요 기능

| 요구 | 기능 | 검증 기준 |
| --- | --- | --- |
| R1 | SHA-256 파일 해시 기반 증분 색인, 섹션/문자 수 청킹, SQLite 영속 저장 | 같은 폴더 재색인 시 임베딩 호출·처리 청크 0개. 변경 파일만 교체하고 삭제 파일의 청크를 제거합니다. |
| R2 | 코사인 유사도 검색, top_k 지정, 파일·섹션·점수 표시 | `--top-k 5`는 청크가 충분하면 5행. 동점은 상대 경로와 청크 순서로 정렬합니다. |
| R3 | 번호 인용 기반 QA, 점수·인용·수치·어휘 근거 검사 | 최고 점수 < 0.33 또는 근거가 없으면 `문서에서 찾지 못했습니다.`. 저점수에서는 LLM을 호출하지 않습니다. |
| R4 | Textual 질문 입력·답·근거 목록·선택한 청크 원문 전체 | 워커에서 색인/답변을 실행하고 이전 요청의 늦은 결과를 무시합니다. |
| R5 | 같은 정답표로 청크 설정별 doc@1 비교 | 제공 정답표 24문항에서 첫 결과의 파일 경로가 기대 파일과 일치한 비율을 계산합니다. |

## 설치

Python 3.13 이상과 uv가 필요합니다.

```bash
cd /Users/k5h00/vibe/tdoc
uv sync
uv run tdoc --help
```

## API 비용 없는 실행

아래 `DOCS`를 자신의 Markdown 폴더로 바꾸면 됩니다. `--provider fake`는 결정론적 단어 빈도 벡터와 FakeLLM을 사용하므로 키·외부 네트워크·유료 API가 필요 없습니다. FakeLLM은 동작 점검용 응답을 만들며 실제 언어 모델의 답변 품질을 재현하지 않습니다.

```bash
export DOCS="$HOME/documents/md"

# 재귀 색인: 기본값은 ## 섹션 분할
uv run tdoc index "$DOCS" --provider fake

# 같은 명령을 다시 실행하면 embedded_chunks=0, embedding_calls=0
uv run tdoc index "$DOCS" --provider fake

# 검색: 청크가 5개 이상이면 정확히 5행
uv run tdoc search "질문" --root "$DOCS" --top-k 5 --provider fake

# 검색 근거를 사용하는 답변
uv run tdoc ask "질문" --root "$DOCS" --min-score 0.33 --provider fake

# TUI: 두 표현은 동일한 진입점
uv run tdoc tui "$DOCS" --provider fake
uv run tdoc "$DOCS" --provider fake
```

TUI에서 질문을 입력하고 Enter를 누릅니다. 근거 목록으로 Tab 이동 후 방향키/Enter로 청크를 선택하면 원문 전체를 읽을 수 있습니다. 원문은 스크롤할 수 있고 `top_k` 입력값은 다음 질문에 적용됩니다. Esc는 질문 입력으로 돌아가며 Ctrl+Q는 종료합니다. 시작 시 증분 색인을 워커에서 실행합니다.

`index`는 통계 JSON 1개를 출력합니다. 검색 stdout은 헤더 없이 다음 네 컬럼의 TSV입니다.

```text
rank<TAB>score<TAB>source<TAB>section
```

점수는 표시할 때만 소수 4자리로 반올림합니다. 내부 순위와 임계값은 원점수를 사용합니다. `source`는 문서 root에 대한 상대 경로이며 본문은 검색 결과 객체와 TUI에 보존됩니다. 검색 결과가 K보다 적으면 존재하는 수만 출력합니다.

## OpenAI 모드

기본 공급자는 `openai`입니다. 기존 셸의 `OPENAI_API_KEY` 환경변수를 상속하며 `.env`를 자동으로 읽지 않습니다. 키가 설정된 셸에서 다음 명령을 실행합니다. 실제 임베딩·답변 요청에는 API 비용이 발생할 수 있습니다.

```bash
uv run tdoc index "$DOCS" --provider openai
uv run tdoc search "질문" --root "$DOCS" --top-k 5 --provider openai
uv run tdoc ask "질문" --root "$DOCS" --min-score 0.33 --provider openai
uv run tdoc tui "$DOCS" --provider openai
```

임베딩은 `text-embedding-3-large`, 답변은 `gpt-4.1-mini`와 temperature 0을 사용합니다. 키와 SDK 클라이언트는 첫 실제 호출 시 읽고 생성합니다. index와 search/ask는 같은 root·chunking·provider를 지정해야 합니다. Fake DB를 실제 모델로 검색하지 않습니다.

## 청크 설정과 평가

`--chunking section`은 줄 시작 `## ` 경계로 분할하며 앞머리를 보존합니다. `--chunking 200`은 Unicode 문자 수 200자 단위로 분할합니다. overlap은 0이며 마지막 잔여 청크도 저장합니다.

제공 `questions.yaml`은 수업 `retrieval-doc.json`의 질문·정답 24개를 보존합니다. 대상은 다음 규정 문서 8개 폴더입니다. 이 정답표를 일반 교안이나 개인 문서 폴더에 그대로 적용하지 않습니다.

```bash
export POLICY_DOCS=/Users/k5h00/port-aio/aio-01d4-stu/Last3Mon/71/data-api/data/docs

uv run tdoc eval questions.yaml --root "$POLICY_DOCS" --chunking section --provider fake
uv run tdoc eval questions.yaml --root "$POLICY_DOCS" --chunking 200 --provider fake
```

실제 모델 비교는 두 명령의 `--provider fake`를 모두 `--provider openai`로 바꿔 실행합니다. eval은 해당 설정으로 증분 색인한 뒤 질문별 top_k=1 검색을 수행하고 LLM은 호출하지 않습니다. 질문 임베딩 비용은 발생할 수 있습니다.

출력은 JSON이며 `correct`, `total`, `doc_at_1`, `percentage`, `summary`, 문항별 `items`, DB 경로, 모델, 질문셋/문서 집합 SHA-256을 포함합니다. 두 실행에서 모델·질문·문서 해시가 같고 DB는 달라야 합니다. `doc@1 = 기대 파일을 첫 번째로 찾은 질문 수 / 전체 질문 수`이며 답변 품질 지표와는 구별합니다.

자신의 폴더에는 별도 정답표를 작성합니다. 기대 파일은 확장자를 포함한 root 상대 경로입니다.

```yaml
questions:
  - question: "비밀번호 최소 길이는?"
    expected_source: "security/password-policy.md"
```

## 안전 설계와 저장 위치

- **무비용 테스트:** 기본 테스트는 Fake 공급자/SDK mock을 사용하고 외부 네트워크 연결을 차단합니다. 실제 모델 평가는 CLI에서 별도로 실행합니다.
- **키 격리:** 환경변수만 사용하고 키를 코드·SQLite·로그에 저장하지 않습니다. 공급자 오류 원문 대신 정제한 오류를 반환하며 sentinel 키로 누출을 검사합니다.
- **DB 분리:** 기본 경로는 프로젝트 `.tdoc/<root-hash>-<config-hash>.sqlite`입니다. root·청크 설정·분할/스키마 버전·공급자·모델·차원을 기준으로 분리합니다. `--db-dir PATH`로 저장 디렉터리를 바꿀 수 있습니다.
- **실패 시 보존:** 수정 파일의 새 임베딩이 성공한 뒤 기존 청크와 해시를 트랜잭션으로 교체합니다. 실패한 파일의 기존 색인은 유지합니다.
- **근거 검사:** 실제 발췌 범위 밖 번호, 무인용, 근거 없는 숫자, 어휘 겹침 부족은 답 초안 전체를 거절합니다. `담당자 연결`은 결과 분류이며 실제 연락 전송은 하지 않습니다. 이 검사가 의미적 사실성을 완전히 보장하지는 않습니다.
- `.tdoc/`, SQLite 및 부속 파일, `.env`, `.venv/`, `runs/`는 Git에서 제외합니다. 저장 문서 안의 임의 비밀을 자동 탐지하는 기능은 없습니다.

search/ask는 없는 DB를 자동 생성하지 않습니다. 같은 설정으로 index를 먼저 실행해야 합니다. 성공 종료 코드는 0, 공급자/저장소 오류는 1, 잘못된 입력·없는 폴더/DB·필수 키 누락은 2입니다.

## 확인된 결과와 남은 검증

2026-10-23, 키를 제거한 `env -u OPENAI_API_KEY uv run pytest -q` 결과는 **99 passed**입니다. 규정 폴더는 section 설정에서 **8파일·33청크**였고 불변 재색인의 임베딩 호출·처리 청크는 모두 **0**이었습니다. TUI의 원문 전체·비동기 응답·오래된 결과 무시·오류 후 재입력은 headless 테스트로 확인했습니다.

| 공급자 | 설정 | doc@1 | 용도 |
| --- | --- | --- | --- |
| fake | section | 9/24 (37.5%) | 무비용 배선/평가 동작 확인 |
| fake | 200 | 10/24 (41.7%) | 무비용 배선/평가 동작 확인 |

두 실행의 문서/질문 해시는 동일하고 DB는 분리됐습니다. 이 수치로 실제 임베딩 모델의 품질이나 최적 청크 크기를 결론내리지 않습니다. 실제 OpenAI 24문항 비교·실제 모델 QA·터미널/교안 폴더 수동 시연의 완료 증거는 아직 기록되지 않았습니다.

```bash
env -u OPENAI_API_KEY uv run pytest -q
git diff --check
```

현재 정답표 보존 테스트는 위 수업 저장소의 절대 경로에 있는 원본 JSON과 규정 파일을 읽습니다. 다른 컴퓨터에서는 그 자료를 준비하고 테스트 경로를 조정해야 합니다. 검증 로그는 로컬 `runs/`에만 남습니다.

상세 계약은 [SPEC.md](SPEC.md), 구현/인수 상태는 [TODO.md](TODO.md), 협업과 발표 기록은 [PROMPTS.md](PROMPTS.md)를 참고하세요. PDF/DOCX, 외부 벡터 DB, 웹 서버, n8n 직접 연동, 다중 사용자, BM25/리랭킹은 이번 범위에서 제외했습니다.
