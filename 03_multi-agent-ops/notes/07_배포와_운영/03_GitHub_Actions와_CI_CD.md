# DevOps·GitHub Actions·CI·배포·보안

## 개발과 운영을 연결하는 이유

### DevOps와 CI/CD를 배우는 이유

DevOps는 **Development(개발)**와 **Operations(운영)**를 합친 말입니다.

- Development: 기능 설계, 코드 작성, Test, 변경 관리
- Operations: 배포, 실행 환경, Server·Network·Database 관리, Monitoring, 장애 대응

과거에는 개발팀이 코드를 만든 뒤 운영팀에 전달하고, 운영팀이 별도의 절차로 배포하는 경우가
많았습니다. 이 과정에서 환경 차이, 수동 작업, 책임 경계 때문에 배포가 느려지거나 문제가
발생하기 쉬웠습니다. DevOps는 개발과 운영을 하나의 연속된 생명주기로 보고, 두 역할이 같은
목표와 정보를 공유하면서 반복 작업을 자동화하는 문화·업무 방식·기술 실천입니다.

```text
계획 → 개발 → Test → Build → 배포 → 실행 → Monitoring → 개선
  ↑_______________________________________________________|
```

DevOps는 특정 제품 하나를 의미하지 않습니다. Docker나 GitHub Actions를 사용한다고 자동으로
DevOps가 완성되는 것도 아닙니다. 작은 변경을 자동 검증하고, 동일한 방식으로 배포하며,
운영 결과를 다시 개발에 반영하는 전체 협업 방식이 핵심입니다.

#### 핵심 목표

- 코드 변경을 빠르고 반복 가능하게 검증합니다.
- 작은 단위로 자주 배포하여 한 번의 변경 위험을 줄입니다.
- 개발 PC와 운영 Server의 실행 환경 차이를 줄입니다.
- 배포 성공 여부를 Health Check로 판단합니다.
- Log·Metric·Trace로 장애 원인을 빠르게 찾습니다.
- Retry·Fallback·Restart로 일시 장애에 대응합니다.
- 변경자, 배포 버전, 실행 결과를 추적할 수 있게 합니다.
- 개발과 운영 사이의 단절을 줄이고 책임과 정보를 공유합니다.

#### 개발자가 코드를 Push하면 일어나는 일

이 과정에서 다루는 기본 자동화 흐름은 다음과 같습니다.

```text
개발자가 개인 Branch에 Push
→ GitHub Actions CI 실행
→ Python Test
→ Compose 설정 검사
→ Docker Image Build
→ Pull Request 검토
→ main Branch 병합
→ CI 다시 실행
→ 운영 배포 승인
→ AWS에 Application 배포
→ Health Check
→ Log·상태·실행 이력 Monitoring
→ 장애 발견 시 복구 또는 다음 코드 개선
```

CI가 실패하면 배포하지 않습니다. Container가 시작되었더라도 Readiness가 실패하면 정상
서비스로 판단하지 않습니다. 배포 후의 Log와 Trace도 개발자가 다음 변경을 판단하는 근거로
사용합니다.

#### 자주 연결되는 기술

| 영역 | 대표 기술·개념 | 이 과정에서의 역할 |
| --- | --- | --- |
| CI/CD | GitHub Actions | Test·Build·승인·AWS 배포 자동화 |
| Container | Docker, Docker Compose | 같은 실행 환경 구성과 서비스 연결 |
| Cloud | AWS EC2 | Container Application 실행 환경 |
| Monitoring | Health Check, Log, Metric, Trace | 서비스 상태와 Agent 실행 흐름 확인 |
| 자동 복구 | Restart, Retry, Fallback | Process·외부 API의 일시 장애 대응 |
| 상태 저장 | PostgreSQL, Redis | 영구 이력과 임시 진행 상태 분리 |
| IaC | Terraform 등 | Infrastructure 설정을 코드로 관리 |
| Orchestration | Kubernetes 등 | 다수 Container의 배치·확장·복구 관리 |
| Automation | Script, Workflow | 사람이 반복하던 절차를 일관되게 실행 |

이 입문 과정에서는 Docker Compose, GitHub Actions, AWS EC2, Health Check, Log·Trace,
Retry·Fallback을 직접 다룹니다. Kubernetes와 Terraform은 DevOps에서 자주 사용되지만 이
과정의 필수 구현 범위에는 포함하지 않습니다.

#### Multi-Agent 서비스에서 DevOps가 더 중요한 이유

일반 Web Service보다 Multi-Agent Service는 LLM, MCP Tool, Redis, PostgreSQL, 외부 API 등
의존 대상이 많습니다. 같은 사용자 요청도 Provider 응답, Tool 상태, Retry 여부에 따라 실행
시간과 결과가 달라질 수 있습니다.

| 운영 질문 | 필요한 방법 |
| --- | --- |
| 어떤 Agent에서 실패했는가? | Agent별 Log와 Trace ID |
| 어떤 Tool을 호출했는가? | MCP 호출 기록과 권한 기록 |
| 왜 재시도했는가? | Retry 횟수와 실패 원인 |
| 어떤 Model이 답했는가? | Provider·Model·Prompt Version 기록 |
| 배포 후 품질이 나빠졌는가? | Evaluation 결과와 배포 Version 비교 |
| Backend는 살아 있지만 준비됐는가? | Liveness와 Readiness 분리 |
| Application 재배포 후 이력이 남는가? | 상태 인프라와 Application 수명 분리 |

따라서 Multi-Agent DevOps는 단순히 Container를 실행하는 것을 넘어 Agent 실행 과정의
관측 가능성, 품질 평가, 권한, 비용, 실패 복구까지 함께 관리해야 합니다.

#### DevOps와 SRE의 차이

DevOps가 개발과 운영을 연결하는 넓은 문화와 실천이라면, SRE(Site Reliability
Engineering)는 신뢰성을 공학적으로 관리하는 운영 접근법입니다. SRE에서는 SLI·SLO,
Error Budget, 장애 대응, 자동화 등을 사용해 “얼마나 안정적이어야 하는가”를 측정합니다.

```text
DevOps: 개발과 운영이 빠르고 안전하게 함께 일하는 전체 방식
SRE: 그중 서비스 신뢰성을 측정하고 유지하는 구체적인 공학 실천
```

이 과정의 Health Check, Monitoring, Auto Healing, Retry, 실행 이력은 DevOps 실습이면서
SRE의 기초 개념으로도 이어집니다.

#### 한 줄 요약

> DevOps는 개발한 코드를 자동으로 검증·배포하고 운영 결과를 다시 개발에 연결하여, 서비스를
> 빠르고 안전하게 개선하는 협업 방식입니다.

## 기본 개념과 Secrets

### 2. 기본 개념

GitHub Actions는 저장소 안의 아래 위치에 workflow 파일을 둡니다.

```text
.github/workflows/ci.yml
```

workflow 파일은 보통 다음 일을 합니다.

```text
1. GitHub 저장소의 코드를 가져옵니다.
2. Python 또는 Node.js 같은 실행 환경을 준비합니다.
3. requirements.txt 또는 package.json 기준으로 패키지를 설치합니다.
4. 테스트를 실행합니다.
5. 필요하면 Docker 이미지를 만들거나 배포를 진행합니다.
```

### 4. Secrets는 언제 쓰는가

API Key, AWS Access Key, Supabase Service Role Key처럼 공개되면 안 되는 값은 GitHub Actions 파일에 직접 적지 않습니다.

대신 GitHub 저장소의 `Settings -> Secrets and variables -> Actions`에 등록합니다.

예:

```text
AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY
AWS_REGION
SUPABASE_URL
SUPABASE_SERVICE_ROLE_KEY
OPENAI_API_KEY
GEMINI_API_KEY
```

workflow에서는 다음처럼 사용합니다.

```yaml
env:
  AWS_REGION: ${{ secrets.AWS_REGION }}
```

중요:

```text
secret 값을 echo로 출력하지 않습니다.
오류 로그에 secret이 찍히지 않도록 주의합니다.
실습이 끝난 뒤 더 이상 쓰지 않는 secret은 삭제합니다.
```

### 6. 자주 나는 오류

| 오류 | 확인할 것 |
| --- | --- |
| `requirements.txt not found` | workflow 실행 위치와 파일 위치가 맞는가 |
| `ModuleNotFoundError` | 패키지 설치 단계가 빠지지 않았는가 |
| `pytest: command not found` | `pytest`가 requirements에 들어 있는가 |
| `secret not found` | GitHub 저장소 secrets에 정확한 이름으로 등록했는가 |
| AWS 권한 오류 | IAM 권한, region, Access Key가 맞는가 |

## CI와 배포·Workflow 읽기

### CI와 배포의 차이

CI는 변경한 코드가 합쳐질 수 있는 상태인지 자동 검사합니다. 배포는 검증된 코드를
실행 환경에 반영합니다. 이 단계에서는 AWS에 접속하거나 서비스를 변경하지 않습니다.

| 단계 | 확인할 질문 | 외부 환경 변경 |
| --- | --- | --- |
| Test | 계약과 API 동작이 유지되는가? | 없음 |
| Compose 검사 | 설정과 환경 변수 참조가 유효한가? | 없음 |
| Image Build | Dockerfile로 Image를 만들 수 있는가? | CI 내부 Image만 생성 |
| Deploy | 실행 서버에 새 버전을 반영하는가? | 있음, 이 단원에서는 제외 |

### Workflow를 읽는 순서

루트의 `.github/workflows/07-runtime-ci.yml`에서 다음 항목을 순서대로 찾습니다.

1. `name`: Actions 화면에 표시되는 이름
2. `on`: Push와 Pull Request 중 언제 실행하는지
3. `permissions`: Workflow의 최소 저장소 권한
4. `jobs`: 서로 독립적인 검사 묶음
5. `steps`: 로컬 명령을 실행하는 순서

각 Step은 로컬에서 실행한 `pytest`, `docker compose config`, `docker compose build`를
깨끗한 Runner에서 다시 실행하는 과정입니다.

#### Runner, Job, Step을 구분하세요

GitHub Actions는 Push한 개발자 PC나 수강생 PC에서 직접 실행되지 않습니다. GitHub가 준비한
새 Linux 가상 머신인 **Runner**에서 실행됩니다. 그래서 내 PC의 `.env`, 실행 중인 Docker
Container, Ollama Model은 CI에 전달되지 않습니다.

```text
GitHub 이벤트(Push 또는 Pull Request)
→ GitHub Runner(ubuntu-latest)를 새로 준비
→ Job: test-and-build 시작
→ Step: Checkout → Python 설정 → 패키지 설치 → Test → Compose 검사 → Image Build
→ 모든 Step 성공: CI 성공 / 하나라도 실패: CI 실패
```

| YAML 항목 | 이 실습의 값 | 의미 |
| --- | --- | --- |
| `runs-on` | `ubuntu-latest` | 매 실행마다 준비되는 Linux Runner |
| `working-directory` | `01_simple-multi-llm-compose` | 이후 `run` 명령이 실행되는 기준 폴더 |
| `uses: actions/checkout@v4` | Checkout Step | 현재 Commit의 소스 코드를 Runner에 내려받음 |
| `uses: actions/setup-python@v5` | Python Step | Python 3.12 설치·선택 |
| `run` | Test·Compose·Build Step | Runner 터미널에서 실제 명령 실행 |

`test-and-build` Job의 Step은 위에서 아래 순서대로 실행됩니다. 예를 들어 Backend Test가
실패하면 Compose 검사와 Image Build는 실행되지 않습니다. 따라서 실패 화면에서는 첫 번째
빨간 Step부터 해결합니다.

#### 이 CI가 확인하는 범위와 확인하지 않는 범위

| 항목 | CI에서 하는 일 | CI에서 하지 않는 일 |
| --- | --- | --- |
| Backend Test | Fake Client로 API 계약·입력 검증·예외 처리를 확인 | OpenAI·Gemini·Ollama에 실제 요청을 보내지 않음 |
| Compose | `docker compose config --quiet`로 YAML·환경 변수 참조 확인 | `docker compose up`으로 DB·Redis를 실제 실행하지 않음 |
| Docker Image | Dockerfile Build 성공 여부 확인 | Registry에 `push`하거나 수업 서버를 변경하지 않음 |

즉 이 단원의 CI는 “코드와 배포 설정이 기본적으로 깨지지 않았는지” 빠르게 확인하는
단계입니다. 실제 PostgreSQL·Redis·Ollama까지 연결한 화면 테스트는 수강생 로컬 환경 또는
별도의 통합 테스트 환경에서 `docker compose up`으로 확인합니다.

### 언제 CI가 실행되는가?

`07-runtime-ci.yml`의 `on:`은 Workflow를 시작하는 이벤트(Trigger)를 정의합니다. 이
Workflow는 `main`뿐 아니라 개발자 개인 브랜치에 Push할 때도 실행됩니다. 단,
배포 실습 폴더의 파일 또는 Workflow 파일 자체가
변경된 경우에만 `paths:` 조건을 통과합니다.

| 설정 | 실행 시점 | 실행되지 않는 경우 |
| --- | --- | --- |
| `push` | 개인 브랜치·`main`에 Commit을 `git push`할 때 | 지정한 경로와 관계없는 파일만 변경한 Push |
| `pull_request` | 개인 브랜치에서 `main` 등 대상 브랜치로 Pull Request를 생성하거나, Pull Request에 새 Commit을 Push할 때 | 수강생 PC에서 단순히 `git pull`할 때 |
| `workflow_dispatch` | GitHub Actions 화면에서 **Run workflow**를 눌러 수동 실행할 때 | 버튼을 누르지 않은 경우 |

여기서 `pull_request`는 GitHub의 **병합 요청**입니다. 로컬 PC에서 원격 변경을 내려받는
`git pull` 명령과는 다른 개념이며, `git pull`만으로 GitHub Actions가 실행되지는 않습니다.

협업 흐름은 보통 다음과 같습니다.

```text
개발자 개인 브랜치에 Push
→ CI 실행
→ Pull Request 생성 또는 갱신
→ CI 재실행
→ 통과한 변경을 main에 병합
→ 이후 CD가 배포 환경에 반영
```

### 보안 원칙

- Pull Request 테스트에 LLM·AWS Secret을 제공하지 않습니다.
- `.env`를 Commit하지 않습니다.
- Workflow 기본 권한은 `contents: read`입니다.
- 자동 AWS 배포는 수동 EC2 배포를 이해한 뒤 04에서 별도로 구성합니다.

## AWS 자동 배포 안전 조건

### 초보자 권장 방식

수업에서는 별도 Container Registry와 Cluster를 추가하지 않고 GitHub Actions가 EC2의 배포
명령을 실행하는 최소 구조만 설명합니다. EC2는 새 서버이므로 `compose.full-stack.yml`로
Frontend·Backend·Redis·PostgreSQL을 함께 실행합니다. 운영 환경에서는 장기 AWS Access
Key보다 GitHub OIDC, Image Registry, 배포 이력과 Rollback을 사용해야 합니다.

### 실행 전 필수 조건

1. 03 수동 배포를 먼저 완료하고 EC2의 배포 프로젝트의 `.env`에
   실제 LLM Key를 만들어 둡니다.
2. Repository Settings → Environments에서 `production` Environment를 만들고, 가능하면
   **Required reviewers**와 `main` Branch 제한을 설정합니다.
3. Workflow가 참조하는 Secret을 `production` Environment에 등록합니다.
4. GitHub-hosted Runner가 EC2의 SSH에 연결할 수 있는 네트워크 정책을 사전에 검토합니다.
   03의 기본 Security Group은 SSH를 `My IP`로만 허용하므로 GitHub-hosted Runner는 기본적으로
   접속할 수 없습니다. 문제 해결을 위해 SSH `0.0.0.0/0`을 열면 안 됩니다.

마지막 항목 때문에 이 예제는 운영자가 네트워크 접근을 별도로 승인한 제한된 교육 환경에서만
실행합니다. 실제 운영에서는 SSM, VPN, Bastion, 또는 보안 정책에 맞는 self-hosted Runner를
검토합니다.

### 필요한 GitHub Environment Secret 예시

```text
AWS_HOST
AWS_USER
AWS_SSH_PRIVATE_KEY
AWS_SSH_KNOWN_HOSTS
```

| Secret | 값 | 주의 |
| --- | --- | --- |
| `AWS_HOST` | EC2 Public DNS 또는 IP | 화면·로그에 불필요하게 출력하지 않음 |
| `AWS_USER` | Amazon Linux 기본 사용자 `ec2-user` | 교육 이미지에 맞는 사용자 확인 |
| `AWS_SSH_PRIVATE_KEY` | 배포 전용 SSH Private Key 전체 | `.pem`을 Git에 넣지 않음 |
| `AWS_SSH_KNOWN_HOSTS` | 운영자가 EC2 지문을 확인한 `known_hosts` 한 줄 이상 | 실행 중 `ssh-keyscan`으로 신뢰하지 않음 |

`AWS_SSH_KNOWN_HOSTS`는 신뢰할 수 있는 관리자 네트워크에서 EC2 지문을 확인한 뒤 준비합니다.
지문이 바뀌면 원인을 확인한 뒤에만 Secret을 갱신합니다. LLM API Key는 GitHub Workflow 로그에
출력하지 않고 EC2의 권한 제한된 `.env`에서 관리합니다.

#### AWS_SSH_KNOWN_HOSTS 생성

이 단계는 앞의 EC2 실습에서 로컬 PC로 SSH 접속에 성공하여 Host Key가 이미
`$env:USERPROFILE\.ssh\known_hosts`에 저장됐다는 전제로 진행합니다. 서버에 다시 접속하거나
서버의 `.ssh`를 수정하지 않고 로컬 파일을 조회합니다. `SHA256:...` Fingerprint만
Secret에 입력하는 것이 아닙니다.

```powershell
$knownHost = ssh-keygen -F <PUBLIC_IPV4_OR_DNS> `
  -f "$env:USERPROFILE\.ssh\known_hosts" |
  Select-String "ssh-ed25519" |
  ForEach-Object { $_.Line }

$knownHost
$knownHost | Set-Clipboard
```

출력된 `<EC2 주소> ssh-ed25519 <긴 공개 Host Key>` 한 줄 전체를 GitHub
`production → Environment secrets`의 `AWS_SSH_KNOWN_HOSTS` 값으로 붙여 넣습니다. `# Host
... found` 주석은 제외합니다. Windows `ssh-keyscan`에서 `unsupported KEX method`가 나면
위처럼 이미 저장된 `known_hosts`를 조회합니다. EC2 Public IP가 바뀌면 `AWS_HOST`와 함께
갱신합니다.

조회 결과가 없다면 주소 변경 또는 최초 접속을 하지 않은 예외이므로, 이때만 EC2 주소와
Fingerprint를 확인하고 SSH로 한 번 접속한 뒤 다시 조회합니다.

### 배포 안전 조건

1. CI 테스트와 Image Build가 먼저 통과합니다.
2. GitHub `production` Environment 승인을 사용합니다.
3. 동일 EC2에 두 배포가 겹치지 않도록 `concurrency`를 사용합니다.
4. Backend Readiness Health가 실패하면 배포 성공으로 처리하지 않습니다.
5. Workflow는 EC2의 기존 `.env`를 복사·출력·덮어쓰지 않습니다.
6. 학생은 실습 종료 후 EC2·EBS·Security Group을 직접 확인하고 정리합니다.
