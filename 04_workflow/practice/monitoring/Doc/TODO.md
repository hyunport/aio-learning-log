# 내 모니터링 시스템

## 목적
- docker compose 파일을 만들어 내가 필요한 시스템 모니터링을 하고 싶어

## 대상
- 내 시스템
- ~/day65-n8n 에 돌고 있는 n8n 컨테이너

## 방법
- 프로메테이스로 원하는 모니터링 정보 구함
- 인플럭스DB 시계열 DB에 저장
- Grafana 로 전체 모니터링


## 폴더 구조
- Doc : 문서 폴더
- compose : docker compose file
    - start.sh : docker compose 시작 스크립트
    - stop.sh : docker compose 종료 스크립트
    - restart.sh : docker compose 재시작 스크립트