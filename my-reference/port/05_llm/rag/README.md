# Vector RAG

| 파일 | 이 파일에서 배우는 내용 |
|---|---|
| `01_chunking.py` | 긴 문서를 겹치는 조각으로 나누는 이유 |
| `02_embeddings.py` | Ollama Embedding API로 문장을 Vector로 변환 |
| `03_vector_search.py` | Cosine Similarity로 의미가 가까운 조각 검색 |
| `04_pgvector_store.py` | PostgreSQL pgvector 저장과 거리 검색 |
| `05_pdf_index.py` | PDF 텍스트 추출→Chunk→Embedding→저장 |
| `06_rag_answer.py` | 검색 문맥만 근거로 답변 생성 |
| `07_cache.py` | 동일 질문의 검색·생성 결과를 Redis에 캐시 |

학습 순서는 `Chunk → Embedding → 저장 → 검색 → Prompt → 답변 → Cache`입니다. `03_vector_search.py`는 메모리에서 원리를 확인하고, `04_pgvector_store.py`는 같은 Vector를 Database에 영구 저장합니다.

