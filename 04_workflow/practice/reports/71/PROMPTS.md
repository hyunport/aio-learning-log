# Lab 01·02에서 사용한 요청문

## 예제 2 · 색인과 검색

```text
두 워크플로우를 만들어 줘. 계약은 AGENTS.md 3절, 노드는 5절.

1. my-work/index.json (웹훅 my-index)
   - 문서: GET http://data-api:8800/docs 로 목록 → 문서마다 GET /docs/<name>
   - 청크: Code 에서 본문을 "## " 섹션마다 하나씩. 청크 글 앞에 문서 제목을 붙인다.
     본문 chunking 이 숫자면 그 글자 수로 자른다 (기본 section, Lab 03에서 씀).
   - 함께 저장: source(문서 name), title, 청크 번호 (Default Data Loader 메타데이터)
   - 저장: 메모리 Vector Store (insert, memoryKey my_policy_docs, clearStore true) + OpenAI Embeddings text-embedding-3-large
   - 결과: { indexed_chunks, chunking }

2. my-work/search.json (웹훅 my-search)
   - question 이 없으면 400
   - 같은 저장소에서 load, topK = 본문 top_k (없으면 3), 메타데이터 포함
   - 저장소가 비어도 멈추지 않게: Always Output Data, 다음 Code 에서 document 가 있는 항목만
   - 결과: { question, hits: [{ rank, source, title, score(소수 셋째 자리), text }], top_score, indexed }

기대 결과는 cases/lab01.json. 끝나면 check 결과와 내가 실행할 push · test 명령을 알려 줘.
```

실행 후 확인:

```bash
uv run tools/flow.py push my-work/index.json my-work/search.json
uv run tools/flow.py call my-index requests/index-section.json -v
uv run tools/flow.py call my-search requests/q-password-length.json -v
uv run tools/flow.py test cases/lab01.json -v
```

## 과제 · 섹션까지 출처, 개수는 요청에서

```text
my-work/index.json 의 Make chunks 에서 청크마다 section(그 청크의 "## " 제목 글자)을 정하고,
Loader 메타데이터에 section 을 더해 줘.
my-work/search.json 의 hits 에 section 을 더해 줘 (없으면 빈 글자).
top_k 는 본문에서 받는다 (기본 3).
cases/lab01-challenge.json, cases/lab01.json 둘 다 통과.
```

`Make chunks`는 실제 `index.json`의 Code 노드 이름으로 바꿔 쓴다. 과제는 기존 파일을 수정해 예제 2의 계약을 유지한다.

실행 후 확인:

```bash
uv run tools/flow.py push my-work/index.json my-work/search.json
uv run tools/flow.py test cases/lab01-challenge.json -v
uv run tools/flow.py test cases/lab01.json -v
```

## Lab 02 · 규정으로 답하기

### 예제 1 · 발췌로만 답하고 출처 붙이기

```text
my-work/policy-qa.json 을 만들어 줘. 계약은 AGENTS.md 3절 규정 Q&A. question 없으면 400.
1. 같은 메모리 저장소(my_policy_docs)에서 load, topK 3, 메타데이터 포함, Always Output Data.
2. Code "Build context": 청크를 [1] [2] [3] 번호 붙인 발췌로, hits(source, title, score), top_score.
3. AI Agent(gpt-4.1-mini, Tool 없음): 발췌로만, 한국어 3문장 이내, 사실마다 [번호],
   없으면 정확히 "규정에서 답을 찾지 못했습니다."
4. Code "Build answer": [번호] → [문서 제목], cited = 인용한 번호의 source, route "자동 답변". 범위 밖 번호는 버린다.
기대 결과 cases/lab02.json 앞 네 케이스.
```

예제 1 실행 후 확인:

```bash
uv run tools/flow.py push my-work/policy-qa.json
uv run tools/flow.py test cases/lab02.json -v
```

### 예제 2 · 관련 없으면 담당자 연결

```text
my-work/policy-qa.json 을 고쳐 줘.
1. Build context 에 min_score = 본문 min_score (없으면 0.33), relevant = top_score >= min_score.
2. If "Relevant?" 를 Build context 뒤에 둔다.
3. relevant 가 아니면 LLM 을 부르지 않고 route "담당자 연결",
   answer "규정에서 답을 찾지 못했습니다. IT 문의 창구로 연결해 드릴게요.", cited [].
4. 결과 모양(route, answer, sources, cited, top_score)은 두 길 모두 같게.
기대 결과 cases/lab02.json 전부.
```

예제 2 실행 후 확인:

```bash
uv run tools/flow.py push my-work/policy-qa.json
uv run tools/flow.py test cases/lab02.json -v
```

### 과제 · 답 검사와 담당자 연결

```text
my-work/policy-qa.json 의 Build answer 에 검사를 더해 줘. 검사마다 {name, passed} 를 checks 에, 실패 이름을 failed 에.
- found_in_policies: "찾지 못했", "포함되어 있지 않", "명시되어 있지 않", "언급이 없", "나와 있지 않" 이 없어야
- cites_excerpt: 인용 번호가 하나 이상
- grounded: 답 글(번호 뺀)의 두 글자 묶음 중 30% 이상이 발췌에 있어야
- numbers_from_policies: 답에 나온 숫자가 모두 발췌에 있어야
failed 가 있으면 route "담당자 연결", answer "규정에서 확실한 답을 찾지 못해 IT 담당자에게 전달했습니다.", draft 에 원래 답.
cases/lab02-challenge.json, cases/lab02.json 둘 다 통과.
```

실행 후 확인:

```bash
uv run tools/flow.py push my-work/policy-qa.json
uv run tools/flow.py test cases/lab02-challenge.json -v --repeat 3
uv run tools/flow.py test cases/lab02.json -v
```

`found_in_policies`의 표현은 먼저 실행 보고서에서 모델이 실제로 쓴 “답을 찾지 못했다”는 문구를 확인해 보완한다. 검사 조건을 조정한 뒤에도 일반 Lab 02 케이스가 통과하는지 확인한다.

## Lab 03 · 검색 품질과 개선

### 과제 · 어려운 질문 해결을 위한 질문 다시 쓰기 (Rewrite query)

```text
my-work/search.json 을 고쳐 줘. 검색 전에 AI Agent "Rewrite query"(gpt-4.1-mini, Tool 없음)를 둔다.
지시: 직원 질문을 규정 문서 검색어 한 줄로 다시 씁니다. 질문의 구어체나 서비스명을 규정 낱말로 바꾸고 검색어만 출력합니다.
예: 암호·비번 → 비밀번호, 그만두면 → 퇴사 장비 반납, 깔다 → 소프트웨어 설치,
    챗GPT·제미나이 → 생성형 AI 서비스 규정, 개인 메일·엑셀 보내기 → 고객 정보 파일 메일 첨부 외부 전송, 폰 → 휴대폰 OTP.
핵심 규정 행위를 중심으로 검색 키워드만 한 줄로 출력.
검색 prompt 는 Rewrite query 의 output. 결과에 query 를 더한다. 나머지 계약은 그대로.
cases/my-cases.json 과 retrieval-doc · retrieval-answer · retrieval-answer3 를 모두 다시 잰다.
```

실행 후 확인:

```bash
uv run tools/flow.py push my-work/search.json
uv run tools/flow.py test cases/my-cases.json -v
uv run tools/flow.py test cases/my-cases.json --repeat 3
uv run tools/flow.py test cases/retrieval-doc.json
uv run tools/flow.py test cases/retrieval-answer.json
uv run tools/flow.py test cases/retrieval-answer3.json
uv run tools/flow.py test cases/lab03-threshold.json
```

