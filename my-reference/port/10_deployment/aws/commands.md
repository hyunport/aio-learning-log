# EC2 배포 명령

## 서버 준비

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"
```

그룹 적용을 위해 다시 로그인한 뒤 확인합니다.

```bash
docker --version
docker compose version
```

## 파일 전송과 실행

로컬에서:

```bash
scp -r port USER@HOST:~/port-app/
```

EC2에서:

```bash
cd ~/port-app/port/10_deployment/docker
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl --fail http://127.0.0.1:8000/health/ready
```

보안 그룹에는 실제로 필요한 포트만 허용합니다. PostgreSQL과 Redis 포트는 외부에 공개하지 않습니다.

