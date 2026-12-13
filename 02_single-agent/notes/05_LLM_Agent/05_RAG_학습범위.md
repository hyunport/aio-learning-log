# RAG의 처리 흐름과 학습 단계

## RAG 개요와 단계별 학습

RAG는 질문에 바로 답하지 않고 관련 문서를 먼저 찾은 다음, 그 문서를 근거로
LLM이 답하도록 만드는 방식입니다.

```text
질문 → 관련 문서 검색 → Context 구성 → Ollama 답변 → 출처 표시
```

### 학습 순서

#### 1단계 · Python만 사용

| 학습 내용 |
| --- |
| RAG 전체 흐름 |
| 문서 Chunk와 출처 |
| 키워드 검색과 top_k |
| 벡터와 코사인 유사도 |
| Context 기반 답변과 답변 제한 |

#### 2단계 · 실제 RAG

| 학습 내용 |
| --- |
| Ollama Embedding, pgvector 저장과 검색 |
| 검색 Context로 Ollama 답변 생성 |
| 동일 질문의 Redis MISS와 HIT |

#### 3단계 · PDF RAG

| 학습 내용 |
| --- |
| PDF 읽기, Chunk 생성, pgvector 저장 |
| PDF Chunk 유사도 검색 |
| PDF Context로 Ollama 답변 생성 |
| PDF 답변을 Redis에 Cache |
