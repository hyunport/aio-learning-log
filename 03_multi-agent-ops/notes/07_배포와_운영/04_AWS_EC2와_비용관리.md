# AWS EC2 아키텍처·접근 제어·비용 관리

## 배포 아키텍처와 리소스

### 학습 아키텍처

```text
Internet → TCP 8501 → EC2 Security Group
                         │
                         ▼
EC2 Linux(Ubuntu Server 24.04 LTS 권장)
├─ frontend :8501 → Host :8501
├─ backend  :8000 → 선택한 실제 LLM API HTTPS
├─ redis    :6379, 외부 비공개
└─ database :5432, 외부 비공개
              └─ postgres_data Volume
```

외부 Browser는 Frontend만 접속합니다. 나머지 서비스는 Docker 내부 Network에서
서비스 이름으로 통신합니다.

### AWS 리소스

| 리소스 | 목적 | 실습 종료 처리 |
| --- | --- | --- |
| EC2 | 네 Container 실행 | Terminate |
| Root EBS | OS·Image·Docker Volume | Delete on termination 확인 |
| Security Group | 22·8501 접근 제어 | 다른 곳에서 미사용 시 삭제 |
| Key Pair | SSH 접속 | 교육 정책에 따라 보관·삭제 |

무료 사용 가능 여부와 비용은 계정·Region·시점에 따라 달라질 수 있으므로 AWS Console의
현재 표시를 확인합니다. 특정 Instance Type을 항상 무료라고 문서에 고정하지 않습니다.

```text
AMI           Ubuntu Server 24.04 LTS x86_64 권장
Instance Type t3.small
Storage       16 GiB gp3 Root EBS
Public IP     Frontend 실습을 위해 활성화
Elastic IP    만들지 않음
```

05부터 06까지 같은 EC2를 재사용하므로 처음부터 `t3.small`을 선택합니다. `t3.micro`는 05의
세 Application Container만 실행될 수 있더라도 06에서 PostgreSQL·Redis까지 추가하고 Image를
Build할 때 메모리가 부족할 가능성이 큽니다. 안정적인 수업 진행이 더 중요하면 강사의 승인
후 `t3.medium`을 선택합니다.

Amazon Linux 2023도 Docker Application 구조상 사용할 수 있지만 계정·리전 정책 때문에
선택할 수 없는 경우가 있습니다. 본 실습의 명령과 GitHub Secret 예시는 Ubuntu의 기본 사용자
`ubuntu`를 기준으로 하며, Amazon Linux를 선택한 경우에만 `ec2-user`로 바꿉니다.

## Key Pair·Security Group·Storage

### 3. Key Pair

Key 파일은 다시 내려받기 어려우므로 안전한 로컬 폴더에 저장합니다.

금지:

- Git 저장소에 Commit
- 메신저·공용 Drive 공유
- README에 Key 내용 붙여넣기
- EC2 서버 내부에 Private Key 업로드

Windows 예시 경로:

```text
.ssh/multi-agent-course.pem
```

실제 사용자 이름으로 바꾸고 Key 파일 경로를 문서나 Git에 저장하지 않습니다.

### 4. Security Group

#### VPC를 새로 만들어야 하나요?

입문 실습에서는 별도의 VPC를 설계하지 않고 현재 Region의 `default VPC`를 사용합니다.
EC2 `Network settings`의 VPC 목록에 `(default)`가 표시되면 새 VPC를 만들지 않습니다.
해당 VPC의 기본 Public Subnet을 선택하고 `Auto-assign public IP`를 `Enable`로 설정합니다.

VPC 목록이 비어 있거나 `(default)` VPC가 없다면 다음 순서로 기본 VPC를 먼저 만듭니다.

```text
VPC Console
→ Your VPCs
→ Actions
→ Create default VPC
```

생성 후 EC2 `Launch instances` 화면으로 돌아가 새로고침합니다. 직접 CIDR, Route Table,
Internet Gateway, NAT Gateway를 구성하는 Custom VPC는 네트워크 전용 심화 실습에서
다룹니다. 특히 이 프로젝트에는 비용이 추가되는 NAT Gateway가 필요하지 않습니다.

서울 Region에서 default VPC가 없다는 안내가 표시되면 `새 VPC를 생성`이 아니라 `새 기본
VPC를 생성`을 선택합니다. 생성 후 EC2 화면에서 VPC 항목에 `(default)`가 표시되는지
확인합니다.

다음 네 항목을 확인합니다.

```text
[ ] VPC 이름 또는 ID 옆에 default가 표시됨
[ ] 선택한 Subnet이 Public IPv4 할당을 지원함
[ ] Auto-assign public IP가 Enable
[ ] 새 Security Group을 이 VPC 안에 생성함
```

다음 두 Inbound Rule만 사용합니다.

| Type | Port | Source | 목적 |
| --- | ---: | --- | --- |
| SSH | 22 | My IP | 관리자 접속 |
| Custom TCP | 8501 | My IP | Streamlit 화면 |

`My IP`는 현재 Browser가 사용하는 Public IP를 AWS가 자동 입력하는 편의 기능입니다.
`Custom`은 허용할 IP 또는 CIDR을 직접 입력한다는 뜻이며 특정 노트북을 식별하는 기능은
아닙니다. 예를 들어 `My IP`가 `203.0.113.10/32`이면 해당 Public IP 하나를 허용합니다.
같은 공유기를 사용하는 다른 기기도 같은 Public IP로 접속할 수 있으며, 네트워크가 바뀌면
두 Rule의 Source를 현재 `My IP`로 갱신합니다.

다음 Rule은 만들지 않습니다.

```text
22    0.0.0.0/0
8000  0.0.0.0/0
```

IP가 변경되어 SSH 접속이 안 되면 SSH Rule의 Source를 현재 `My IP`로
갱신합니다. 문제 해결을 위해 22번 포트를 전체 인터넷에 열지 않습니다.

### 5. Storage 구성

| 항목 | 권장값 |
| --- | --- |
| Volume 수 | 1개 |
| Size | `16 GiB` |
| Volume type | `gp3` |
| IOPS·Throughput | 기본값 |
| Encryption | 계정 기본 설정 사용 |
| Delete on termination | Enable |

별도 EBS Volume은 만들지 않습니다. Database Volume은 없지만 운영체제, Docker Image 세 개,
Build Cache와 Log 공간이 필요하므로 기본 8 GiB보다 16 GiB를 권장합니다.

EC2 생성 화면의 `File systems`는 EFS 같은 공유 파일 시스템을 연결하는 별도 항목입니다.
이번 프로젝트에서는 `None`으로 두고 `Add file system`을 선택하지 않습니다. Ubuntu Root
파일 시스템은 AMI가 자동 구성하므로 직접 포맷하거나 Mount하지 않습니다.

## 계정과 비용의 기본 주의

### 2. 계정 생성 전 주의

AWS는 무료 사용량이 있더라도 사용 방식에 따라 비용이 발생할 수 있습니다.

반드시 아래 기준을 지킵니다.

```text
실습 전 예산 알림을 설정합니다.
사용하지 않는 리소스는 바로 삭제합니다.
Access Key를 GitHub나 문서에 올리지 않습니다.
실습 리전은 수업에서 정한 리전을 사용합니다.
개인 결제 카드 사용 시 비용 알림 메일을 자주 확인합니다.
```

### 4. MFA 설정

MFA는 로그인할 때 비밀번호 외에 인증 앱의 숫자 코드를 한 번 더 확인하는 보안 방식입니다.

진행 순서:

```text
1. AWS Console 로그인
2. 우측 상단 계정 이름 클릭
3. Security credentials 선택
4. Multi-factor authentication 설정
5. Google Authenticator, Microsoft Authenticator 같은 앱 연결
```

### 5. 예산 알림 설정

실습 전 반드시 예산 알림을 설정합니다.

추천 기준:

```text
월 예산: 5달러 또는 수업에서 정한 금액
알림: 50%, 80%, 100%
알림 이메일: 자주 확인하는 이메일
```

진행 순서:

```text
1. AWS Console에서 Billing and Cost Management 검색
2. Budgets 선택
3. Create budget 선택
4. Cost budget 선택
5. 월 예산 금액 입력
6. 알림 기준과 이메일 입력
7. 생성
```

## 실습 리소스 정리

리소스 정리는 AWS 실습의 필수 완료 항목입니다.

> 이 문서는 모든 AWS 실습을 끝냈을 때 사용하는 최종 정리 절차입니다.
> 날씨 MCP 기본 배포 실습를 마치고 바로
> 날씨 MCP 상태 보존 실습를 진행한다면 EC2를 Terminate하지 않습니다.
> 05 Application Container만 중지하고, EC2·Security Group·Key Pair·Docker를 06에서
> 재사용합니다. 06까지 마치고 보존할 데이터를 확인한 뒤 이 문서의 Terminate 절차를
> 수행합니다.

### 2. 필요한 결과 보관

종료 전에 다음 자료만 로컬 문서에 기록합니다.

- Frontend 정상 화면
- Backend Health 결과
- `docker compose -f compose.full-stack.yml ps`
- 장애 전후 로그 일부
- 배운 점

실제 개인정보·SSH Key·계정 ID 전체는 제출물에 포함하지 않습니다.

### 3. EC2 Terminate

AWS Console:

1. EC2 `Instances`를 엽니다.
2. 본인이 만든 `multi-agent-simple-compose`를 선택합니다.
3. Instance ID를 다시 확인합니다.
4. `Instance state`에서 `Terminate instance`를 선택합니다.
5. 영구 삭제임을 이해한 뒤 확인합니다.
6. 상태가 `shutting-down` 또는 `terminated`로 바뀌는지 확인합니다.

`Stop`만 선택하면 인스턴스 사용 비용은 멈출 수 있지만 EBS 같은 저장 리소스
비용은 남을 수 있습니다. 실습이 완전히 끝났다면 교육 정책에 따라 Terminate하고
연결 리소스를 확인합니다.

### 4. EBS 확인

1. EC2 Console의 `Volumes`를 엽니다.
2. 기록해 둔 Root Volume ID를 찾습니다.
3. `Delete on termination`이 적용되어 삭제됐는지 확인합니다.
4. 남아 있는 Volume을 발견하면 다른 인스턴스가 사용 중인지 먼저 확인합니다.
5. 삭제 대상이 확실하지 않으면 임의 삭제하지 말고 강사에게 확인합니다.

### 5. 추가 리소스 확인

이번 실습에서는 만들지 않아야 하지만 다음 항목을 확인합니다.

```text
[ ] Elastic IP 없음
[ ] Snapshot 없음
[ ] Load Balancer 없음
[ ] NAT Gateway 없음
[ ] RDS 없음
[ ] ElastiCache 없음
```

### 6. Security Group

본 실습에서 만든 Security Group이 다른 인스턴스에서 사용되지 않는지 확인한 뒤
교육 정책에 따라 삭제합니다.

Key Pair는 다음 수업에서 재사용할지 강사 정책에 따라 결정합니다. 로컬 Private
Key 파일을 Git에 Commit하지 않습니다.

### 7. 최종 체크

```text
[ ] Compose를 종료했다.
[ ] EC2를 Terminate했다.
[ ] Root EBS 삭제 여부를 확인했다.
[ ] Elastic IP와 Snapshot이 없음을 확인했다.
[ ] Security Group 사용 여부를 확인했다.
[ ] AWS Console Region을 다시 확인했다.
[ ] 비용·사용량 화면을 확인했다.
```
