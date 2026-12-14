# 배포 리소스 정리

```bash
cd ~/port-app/port/10_deployment/docker
docker compose down
docker image prune
```

학습을 끝냈다면 AWS Console에서 EC2 인스턴스, 고정 IP, Load Balancer, 스냅샷 등 비용이 발생하는 리소스를 각각 확인합니다. 데이터가 필요하면 백업한 뒤 Volume을 삭제합니다.

