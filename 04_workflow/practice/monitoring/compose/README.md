# 모니터링 스택

이 스택은 실행 중인 `day65-n8n`과 독립적으로 동작한다. 아키텍처와 완료 기준은 [SPEC.md](../Doc/SPEC.md), 구현 순서는 [IMP-PLAN.md](../Doc/IMP-PLAN.md)를 참고한다.

## 시작

```bash
./compose/start.sh
```

첫 실행 시 `compose/.env`에 임의의 관리자 비밀번호와 InfluxDB 토큰을 생성한다. 이 파일은 버전 관리에서 제외한다. Grafana 주소는 `http://127.0.0.1:3000`, 사용자명은 `admin`이며 비밀번호는 `.env`의 `GRAFANA_ADMIN_PASSWORD`다. Prometheus는 `http://127.0.0.1:9090`, InfluxDB는 `http://127.0.0.1:8086`에 로컬로만 열린다.

실행 중인 n8n의 네트워크가 `day65-n8n_default`가 아니면 `.env`의 `N8N_NETWORK`를 수정한다. `start.sh`가 네트워크 존재를 확인한다. n8n 자체 `/metrics`는 현재 공개 포트 설정 때문에 활성화하지 않는다. 웹 접근성과 컨테이너 자원 지표는 수집한다. Docker 지표 수집기는 WSL2에서 cAdvisor가 개별 컨테이너를 찾지 못해 Docker API 기반으로 구현했다.

## 운영

```bash
./compose/restart.sh
./compose/stop.sh
docker compose --project-directory compose --env-file compose/.env -f compose/compose.yml ps
docker compose --project-directory compose --env-file compose/.env -f compose/compose.yml logs --tail=100 prometheus telegraf grafana
```

`stop.sh`는 모니터링 컨테이너만 중지하고 볼륨은 보존한다. 기존 n8n 스택은 건드리지 않는다. `compose/.env`와 Docker 영속 볼륨(`monitoring_prometheus-data`, `monitoring_influxdb-data`, `monitoring_influxdb-config`, `monitoring_grafana-data`)은 백업 대상이다. InfluxDB의 저장 기간은 90일, Prometheus는 7일로 시작한다. 필요하면 실제 저장량을 보고 조정한다.

## 장애 확인

Prometheus Targets에서 `node`, `docker`, `n8n-web`의 `UP` 상태를 확인한다. Grafana의 모니터링 대시보드에서 데이터가 비면 먼저 Targets와 Telegraf 로그를 확인한다. `sandbox-certs`는 성공 후 종료가 정상이며 `runners`는 유휴 상태에 따라 종료될 수 있다. Docker 지표 수집기는 Docker 소켓을 읽으므로 이 스택의 실행 권한을 신뢰할 수 있는 관리자에게만 준다.
