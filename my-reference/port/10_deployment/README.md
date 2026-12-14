# 배포

| 위치 | 이 파일에서 배우는 내용 |
|---|---|
| `docker/Dockerfile.backend` | FastAPI용 Python 이미지 구성 |
| `docker/Dockerfile.frontend` | Streamlit용 Python 이미지 구성 |
| `docker/Dockerfile.monitor` | 운영 Monitor용 Streamlit 이미지 구성 |
| `docker/compose.yml` | Backend·Frontend·PostgreSQL·Redis 연결 |
| `docker/commands.md` | Docker 빌드·실행·확인·중지·정리 명령 |
| `github-actions/ci.yml` | Push와 PR에서 테스트·Compose·Build 검증 |
| `github-actions/cd.yml` | main 검증 후 EC2에 배포하는 과정 |
| `aws/architecture.md` | 로컬과 AWS의 구성 요소 관계 |
| `aws/commands.md` | EC2 준비부터 배포 검증까지의 명령 |
| `aws/cleanup.md` | 컨테이너와 AWS 리소스 정리 기준 |

배포 대상 애플리케이션은 `11_projects/04_multi_agent_service` 하나만 사용합니다. 동일한 앱 복사본을 배포 단계별로 만들지 않습니다.
