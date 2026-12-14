# 배포 가능한 Auto-Healing Multi-agent Service

## 이 프로젝트에서 배우는 내용

장애 이벤트를 Supervisor가 접수하고 Diagnosis·Guardrail·Executor·Validation·Reporter Agent가 순서대로 처리하는 API를 UI·Monitor·Docker로 배포합니다.

| 위치 | 이 파일에서 배우는 내용 |
|---|---|
| `backend/app.py` | 장애 접수, Agent 협업, 승인 경계, 복구 검증, 기록 API |
| `frontend/app.py` | 장애 입력과 단계별 결과 확인 |
| `monitor/app.py` | 최근 Incident와 Agent 실행 단계 Monitor |
| `backend/test_app.py` | 정상 복구·승인 필요·복구 실패 시나리오 |

```powershell
cd port/11_projects/04_multi_agent_service/backend
pip install -r requirements.txt
uvicorn app:app --reload
pytest test_app.py -q
```

별도 터미널에서:

```powershell
streamlit run port/11_projects/04_multi_agent_service/frontend/app.py
```

Monitor는 다음과 같이 실행합니다.

```powershell
streamlit run port/11_projects/04_multi_agent_service/monitor/app.py --server.port 8502
```

복구 명령은 학습 환경을 보호하기 위해 시뮬레이션합니다. `retry`, `reconnect`, `fallback`은 자동 허용하고 `restart`는 명시적 승인이 있어야 실행됩니다. Docker 실행 시 Incident는 PostgreSQL에 저장되고 Redis 채널에도 발행됩니다.
