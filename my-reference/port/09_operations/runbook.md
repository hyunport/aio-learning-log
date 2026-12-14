# 장애 대응 Runbook

1. `/health/live`로 프로세스 실행 여부를 확인합니다.
2. `/health/ready`에서 실패한 의존성을 확인합니다.
3. 같은 Trace ID의 Backend·Agent·MCP 로그를 모읍니다.
4. 설정 변경, 재시작, Provider 전환 중 가장 작은 복구 작업을 선택합니다.
5. Readiness와 대표 사용자 요청을 다시 검증합니다.
6. 발생 시각, 원인, 조치, 재발 방지 항목을 Incident에 기록합니다.

데이터 삭제, 예약 취소, 비용이 발생하는 복구 작업은 별도 승인을 받습니다.

