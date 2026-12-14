# Database와 상태 저장

| 파일 | 이 파일에서 배우는 내용 |
|---|---|
| `schema.sql` | 사용자·대화·메시지 테이블의 관계와 인덱스 |
| `01_supabase_crud.py` | Supabase 테이블의 생성·조회·수정·삭제 |
| `02_auth.py` | Bearer Token으로 사용자 정보를 확인하는 흐름 |
| `03_postgres_history.py` | PostgreSQL에 대화 기록을 영구 저장하는 방법 |
| `04_redis_cache.py` | Redis 캐시 키와 TTL 사용법 |
| `05_session_memory.py` | Redis 단기 기억과 PostgreSQL 장기 기억의 역할 분리 |
| `06_rls.sql` | 사용자별 행 접근을 Database 정책으로 제한하는 방법 |
| `07_user_isolation.py` | Cache Key와 Query에 사용자 ID를 포함하는 이유 |
| `08_memory_control.py` | 사용자가 자신의 기억을 내보내고 삭제하는 방법 |
| `09_fastapi_supabase.py` | 인증 사용자 범위로 Supabase를 호출하는 FastAPI 구조 |
| `10_service_logs.py` | 요청·응답·오류를 구조화된 서비스 로그로 저장하는 방법 |
| `11_redis_atomic_update.py` | 동시 수정 충돌을 막는 Redis WATCH·MULTI |
| `12_postgres_upsert.py` | 사용자 기억을 고유 키 기준으로 생성하거나 갱신하는 방법 |
| `13_hybrid_restore.py` | Redis 세션이 없을 때 PostgreSQL 기록으로 복원하는 방법 |
| `14_personalization.py` | 동의한 안전한 기억만 Prompt에 사용하는 방법 |

PostgreSQL은 재시작 후에도 남아야 하는 데이터에, Redis는 빠르게 읽고 만료시킬 상태에 사용합니다.
