# 모니터링 시스템 사양

기준: [TODO.md](TODO.md) · 실행 절차: [IMP-PLAN.md](IMP-PLAN.md)

## 목적

호스트와 현재 실행 중인 n8n 스택의 상태를 한곳에서 확인하고, 시계열 지표를 보관한다. `TODO.md`의 구성 방향에 따라 Prometheus가 지표를 수집하고, InfluxDB가 장기 보관하며, Grafana가 시각화한다.

## 모니터링 대상

- 호스트: CPU, 메모리, 디스크 사용량과 파일시스템 여유 공간, 네트워크 송수신량, 가동 시간.
- Docker: 컨테이너별 실행 상태, CPU, 메모리, 네트워크, 재시작 여부. 수집 방식의 권한과 지원 범위는 구현 단계에서 검증한다.
- n8n 스택: `day65-n8n` 프로젝트의 n8n, runners, sandbox-api, sandbox-runner, searxng, ollama 상태. n8n 자체 지표는 실제 버전의 메트릭 기능을 확인한 뒤 활성화한다.
- 서비스 접근성: n8n 웹 엔드포인트와 각 내부 서비스의 건강 상태. 인증이 필요한 엔드포인트의 자격 증명은 저장소에 기록하지 않는다.

현재 n8n 스택의 Compose 작업 디렉터리는 `/home/playdataport5325/port-aio/aio-01d4-stu/Last3Mon/65/n8n`이다. 이 디렉터리의 `compose.yml`이 별도 `aio-n8n` 설치의 Compose 파일을 포함하며, `compose.override.yml`도 적용된다. 연결할 Docker 네트워크 이름은 실행 중인 프로젝트를 기준으로 확인한다.

## 구성

```mermaid
flowchart LR
    Host[호스트] --> Node[node exporter]
    Docker[Docker 컨테이너] --> Cadvisor[cAdvisor 또는 대체 수집기]
    N8N[n8n /metrics] -. 안전한 접근 경로 확보 후 .-> Prom[Prometheus]
    Web[n8n 웹 응답] --> Probe[HTTP 상태 점검 수집기]
    Node --> Prom
    Cadvisor --> Prom
    Probe --> Prom
    Prom -->|선별된 현재 시계열| Telegraf[Telegraf]
    Telegraf -->|쓰기| Influx[InfluxDB 2.x]
    Prom -->|현재 상태·단기 조회| Grafana[Grafana]
    Influx -->|장기 추세| Grafana
```

| 구성 요소 | 역할 |
| --- | --- |
| node exporter | 호스트 지표 제공 |
| Docker 지표 수집기 | Docker API에서 컨테이너별 자원·실행 상태 제공 |
| Prometheus | 지표 수집, 단기 보관, 수집 대상 상태 확인 |
| Telegraf | Prometheus의 집계 지표를 읽어 InfluxDB에 기록 |
| InfluxDB | 장기 시계열 보관 |
| Grafana | Prometheus와 InfluxDB 데이터 소스 및 대시보드 제공 |

Prometheus에서 InfluxDB로의 전달은 Telegraf가 Prometheus `/federate`에서 **선별한 시계열**을 읽는 방식으로 구현한다. `/federate` 요청에는 `match[]` 선택자가 필요하다. 전체 지표를 무조건 복제하지 않고 실제 수집량·라벨·타임스탬프를 확인하여 중복 기록과 과도한 시계열 수를 제한한다. Grafana는 즉시 상태 조회에는 Prometheus, 장기 추세에는 InfluxDB를 사용한다.

### 수집 대상별 기준

| 영역 | 대표 값 또는 상태 | 수집 방법 | 화면 |
| --- | --- | --- | --- |
| 호스트 | CPU, 메모리 가용량, 디스크 여유, 네트워크 송수신, 가동 시간 | node exporter | 현재 값, 24시간·7일 추세 |
| Docker | 컨테이너별 CPU·메모리·네트워크, 존재 여부 | Docker API 기반 수집기 | n8n 서비스별 사용량 |
| n8n 접근성 | 웹 요청 성공 여부, 응답 시간 | HTTP 상태 점검 수집기 | 정상/장애와 지연 |
| n8n 내부 | 실제 버전에서 제공하는 실행·프로세스 지표 | n8n `/metrics` | 확인된 메트릭의 추세 |
| 수집 파이프라인 | Prometheus 수집 성공, InfluxDB 최신 기록 시각 | 각 서비스 상태 및 조회 | 누락·지연 확인 |

`sandbox-certs`는 성공적으로 종료하는 초기화 작업이며 `runners`는 유휴 상태에서 종료될 수 있다. 이들을 단순히 “중지 = 장애”로 판정하지 않는다. 계속 실행되어야 하는 서비스와 판정 기준을 분리하고, 컨테이너 이름 대신 Compose 프로젝트·서비스 라벨을 우선 사용한다.

### 초기 운영값

| 항목 | 시작값 | 확정 기준 |
| --- | --- | --- |
| Prometheus 수집 간격 | 30초 | 호스트 부담과 필요한 해상도 |
| Prometheus 보관 | 7일 | 실제 디스크 사용량 |
| InfluxDB 전달 간격 | 1분 | 장기 추세 해상도와 기록량 |
| InfluxDB 보관 | 90일 | 실제 데이터 크기와 보관 목적 |

이 값은 구현 시작점이며 실제 수집량을 측정한 뒤 조정한다. 메트릭 이름과 쿼리도 수집 결과를 확인한 뒤 정한다.

## 배포 구조

- 이 저장소의 `compose/`에 독립적인 모니터링 Compose 스택과 설정 파일을 둔다.
- `compose/start.sh`, `compose/stop.sh`, `compose/restart.sh`는 해당 스택만 조작한다. 기존 n8n 스택의 시작과 종료는 담당하지 않는다.
- n8n 메트릭 수집이 필요하면 모니터링 스택을 실행 중인 n8n 네트워크에 연결한다. 호스트 및 컨테이너 지표 수집에 필요한 마운트와 권한은 최소 범위로 설정한다.
- Grafana 등 관리 UI는 기본적으로 로컬 호스트에만 게시한다. 외부 접속이 필요하면 별도 접근 제어를 설계한다.
- InfluxDB 초기 토큰과 비밀번호는 예시 환경 변수 파일로만 설명하고 실제 값은 버전 관리에서 제외한다.
- Prometheus, InfluxDB, Grafana의 데이터는 영속 볼륨에 보관한다.
- 이미지 버전은 재현 가능한 태그로 고정한다. 수집기의 호스트 마운트와 Docker 소켓 접근은 읽기 전용 및 최소 권한을 우선 검토한다.
- WSL2에서 cAdvisor가 개별 컨테이너를 찾지 못해 Docker API 기반 수집기를 사용한다. Docker 소켓 마운트가 읽기 전용이어도 API 권한은 읽기 전용으로 제한되지 않으므로 수집기와 설정의 접근 권한을 관리자에게만 준다.
- n8n의 `/metrics`는 기본 비활성이다. 현재 포함된 n8n Compose는 `5678:5678`을 게시하므로, 메트릭을 활성화하기 전에 외부에서 해당 경로에 접근할 수 없도록 포트 바인딩 또는 프록시 접근 제어를 해결한다. 안전한 경로가 없으면 내부 메트릭 활성화를 보류하고 웹 접근성·컨테이너 지표부터 제공한다.

## 완료 기준

1. 스크립트로 모니터링 스택을 시작, 중지, 재시작할 수 있다.
2. Prometheus 대상 화면에서 호스트와 컨테이너 지표 수집이 정상으로 표시된다.
3. n8n 서비스의 가동 상태가 Grafana에서 확인된다. n8n 내부 지표를 활성화한 경우 해당 지표도 표시된다.
4. InfluxDB에 수집 지표가 기록되고 재시작 후에도 조회된다.
5. Grafana에서 호스트, Docker, n8n 상태와 기간별 추세를 조회할 수 있다.
6. 모니터링 스택을 중지해도 기존 n8n 스택은 계속 실행된다.
7. 관리 UI가 로컬 접속으로 제한되고 실제 토큰은 저장소에 없으며, 활성화한 n8n `/metrics`는 외부에서 접근할 수 없다.

### 검증 방법

| 기준 | 확인 방법 |
| --- | --- |
| 시작·중지·재시작 | 세 스크립트 실행 전후에 모니터링 프로젝트 상태 확인 |
| 수집 성공 | Prometheus Targets와 대표 지표의 최신 샘플 확인 |
| 장기 보관 | InfluxDB에서 이전 시점 조회 및 재시작 후 재조회 |
| 대시보드 | 현재 값과 기간별 추세, 빈 데이터 표시 확인 |
| 독립 운영 | 모니터링 스택 중지 후 n8n 웹 응답과 컨테이너 상태 확인 |
| 접근 제한 | UI 바인딩 주소, 비밀값 제외, 메트릭 외부 차단 확인 |

## 범위와 제약

이번 사양은 지표 수집과 시각화에 집중한다. 알림 규칙, 로그 수집, 공개 인터넷 접근, n8n 스택의 재구성은 별도 요구사항으로 다룬다. 실제 Docker 네트워크 이름, 수집기 권한, n8n 메트릭 노출 방식과 보관 용량은 구현 전에 실행 환경에서 확인한다.

## 참고 문서

- [n8n Prometheus 메트릭 활성화](https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/configuration-examples/enable-prometheus-metrics/)
- [Prometheus federation](https://prometheus.io/docs/prometheus/latest/federation/)
- [Telegraf Prometheus 입력](https://docs.influxdata.com/telegraf/v1/input-plugins/prometheus/)
- [Telegraf InfluxDB v2 출력](https://docs.influxdata.com/telegraf/v1/output-plugins/influxdb_v2/)
