# Docker 명령어

아래 명령은 `port/10_deployment/docker`에서 실행합니다.

```powershell
docker compose config                 # 설정과 환경변수 확인
docker compose build                  # 이미지 생성
docker compose up -d                  # 백그라운드 실행
docker compose ps                     # 컨테이너와 Health 확인
docker compose logs -f backend        # Backend 로그 확인
docker compose restart backend        # Backend만 재시작
docker compose down                   # 컨테이너와 네트워크 종료
docker compose down --volumes         # 저장 데이터까지 삭제(주의)
```

일반 종료에는 `down`을 사용합니다. `--volumes`는 PostgreSQL과 Redis 데이터를 삭제해야 할 때만 사용합니다.

