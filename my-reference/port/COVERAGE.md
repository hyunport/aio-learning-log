# 기존 과정 학습 항목 대응표

이 문서는 기존 `aidevs`의 학습 내용을 `port`에서 어디에 반영했는지 추적합니다.

상태 기준:

- `완전 반영`: 해당 주제를 실행 가능한 코드와 설명으로 학습할 수 있음
- `부분 반영`: 기본 흐름만 있으며 기존 과정의 일부가 빠짐
- `보완 예정`: 기존 과정에는 있지만 현재 `port`에 없음
- `참조`: 별도 복사 없이 더 완전한 다른 예제를 사용

| 기존 영역 | 핵심 학습 항목 | port 대응 위치 | 상태 |
|---|---|---|---|
| Python 기본 | 변수, 조건, 반복, 자료구조, 함수, 파일 | `01_python` | 완전 반영 |
| Python 고급 | Import, 예외·디버깅, 테스트, 프로젝트 구조 | `01_python/07~10` | 완전 반영 |
| Git·GitHub | Commit, Branch, Merge, 원격 협업 | `01_python/git-commands.md` | 완전 반영 |
| FastAPI | Routing, 검증, CRUD, 비동기, DI, Middleware, Test | `02_backend` | 완전 반영 |
| Supabase | Table CRUD, Auth, RLS, FastAPI 연결 | `03_database` | 완전 반영 |
| Redis·기록 | Cache, Session, TTL, 사용자 격리, 장기 기록 | `03_database` | 완전 반영 |
| Streamlit 기본 | 입력, Layout, Theme, Form | `04_frontend` | 완전 반영 |
| Streamlit 데이터 | 표, Chart, File, Dashboard | `04_frontend` | 완전 반영 |
| Frontend 상태 | Session, 인증, Cache, 오류·Loading | `04_frontend` | 완전 반영 |
| LLM 기본 | 단일·연속 대화, Provider, Parameter | `05_llm` | 완전 반영 |
| Prompt | Template, Few-shot, Injection 방어 | `05_llm/06~07` | 완전 반영 |
| Multimodal | 이미지 분석, 음성 생성 | `05_llm/08~09` | 완전 반영 |
| RAG | Chunk, Embedding, Vector, pgvector, PDF, Cache | `05_llm/rag` | 완전 반영 |
| Tool Use | Schema, 선택, 인자 보완, 안전 실행, 반복 | `06_agent` | 완전 반영 |
| Memory | Redis/PostgreSQL, 격리, 복원, 삭제 | `03_database`, `07_mcp` | 완전 반영 |
| Human Approval | Pause, 저장, 승인·거절, 재개, 2단계 승인 | `06_agent/09~10` | 완전 반영 |
| Self-Reflection | 평가, 수정 전략, 반복 제한 | `06_agent/11_self_reflection.py` | 완전 반영 |
| LangGraph | State, Node, Edge, 조건 분기 | `06_agent/langgraph` | 완전 반영 |
| MCP | Tool, Resource, HTTP, stdio, Client, Agent Loop | `07_mcp` | 완전 반영 |
| Multi-agent | 역할, 계약, Router, Supervisor, 병렬·순차 | `08_multi_agent` | 완전 반영 |
| Handoff | 최소 Context, 소유권, 거절·실패 | `08_multi_agent/11_handoff.py` | 완전 반영 |
| Multi-agent 안전 | Injection, 권한, 승인, 멱등성, 접근 제어 | `08_multi_agent/14_guardrails.py` | 완전 반영 |
| 운영 | Retry, Fallback, Health, Trace, Incident | `09_operations` | 완전 반영 |
| 서비스 운영 | 실행 이력, Dashboard, Release Gate, 배포 전략 | `09_operations/07~10` | 완전 반영 |
| Docker | Image, Compose, Health, Volume, 명령 | `10_deployment/docker` | 완전 반영 |
| CI/CD | Test, Build, Deploy, Secret | `10_deployment/github-actions` | 완전 반영(복사형 예시) |
| AWS | EC2 준비, 배포, 검증, 정리 | `10_deployment/aws` | 완전 반영(실제 배포 미검증) |
| 실시간 로그 프로젝트 | Supabase, Redis Pub/Sub, SSE, Dashboard | `11_projects/01_fullstack_service` | 완전 반영 |
| 단일 Agent 프로젝트 | Multi-tool, LangGraph, Reflection | `11_projects/02_agent_service` | 완전 반영 |
| MCP 프로젝트 | HTTP·stdio 통합 Agent | `11_projects/03_mcp_service` | 완전 반영 |
| Auto-Healing 프로젝트 | 진단, 복구, 검증, 보고, Monitor | `11_projects/04_multi_agent_service` | 완전 반영 |

보완이 끝날 때 모든 `부분 반영`과 `보완 예정`을 다시 검사하며, 제외된 항목은 이유를 별도로 기록합니다.
