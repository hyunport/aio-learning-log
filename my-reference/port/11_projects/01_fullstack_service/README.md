# 실시간 서비스 로그 Dashboard

## 이 프로젝트에서 배우는 내용

FastAPI가 서비스 로그를 Supabase에 저장하고 Redis Pub/Sub으로 전달하며, SSE와 Streamlit Dashboard가 새 이벤트를 표시하는 흐름을 학습합니다.

## 파일별 학습 내용

| 파일 | 이 파일에서 배우는 내용 |
|---|---|
| `backend.py` | 로그 저장, Redis Publish, SSE Stream과 Memory Fallback |
| `dashboard.py` | 로그 입력, 최근 로그 표, 수준별 Chart 표시 |
| `schema.sql` | Supabase 서비스 로그 Table과 조회 Index |

```powershell
cd port/11_projects/01_fullstack_service
uvicorn backend:app --reload
streamlit run dashboard.py
```

화면은 Supabase나 Redis에 직접 접근하지 않고 Backend API만 사용합니다.

