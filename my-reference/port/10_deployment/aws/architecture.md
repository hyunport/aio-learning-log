# AWS 배포 구조

```text
사용자 ──8501──> Incident UI ──┐
운영자 ──8502──> Monitor ──────┴──8000──> FastAPI
                                             ├──5432──> PostgreSQL
                                             └──6379──> Redis Pub/Sub
```

학습 환경에서는 한 EC2에서 Docker Compose로 실행합니다. 실제 운영에서는 HTTPS, Load Balancer, 관리형 Database, 비밀값 저장소, 백업 정책을 추가해야 합니다.
