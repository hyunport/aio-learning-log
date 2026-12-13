# TURL 구현 결과

## 1단계: 프로젝트 구성
- [x] `pyproject.toml`과 `uv.lock` 생성, Textual 8.2.8 설치
- [x] `uv run turl` 및 모듈 실행 진입점 구성

## 2단계: 프로그램 구현
- [x] URL, GET/POST/PUT/DELETE 선택 버튼, JSON 스위치, 본문 입력창 구현
- [x] Enter 실행, Ctrl+J 본문 줄바꿈, Ctrl+Q 종료 구현
- [x] 셸을 거치지 않는 별도 curl 프로세스와 비동기 응답 처리 구현
- [x] 응답 헤더·본문·HTTP 상태·소요 시간, 입력 및 실행 오류 표시
- [x] 요청 중 중복 실행 방지, 시간 제한 및 취소 시 프로세스 정리

## 3단계: 검증과 안내
- [x] `uv run --offline pytest -q`: 12개 통과
- [x] 실제 로컬 HTTP 서버로 네 가지 메서드, UTF-8 JSON, 일반 본문, HTTP 422 응답 검증
- [x] 잘못된 URL과 JSON 검증
- [x] Textual 화면에서 Enter 요청 실행, Ctrl+J 줄바꿈, JSON 오류 표시 검증
- [x] `README.md`에 실행법, 키보드 조작, 원본 회의록 예제와 제한사항 작성

## 검증 범위

테스트용 로컬 서버와 Textual 헤드리스 화면에서 검증했습니다. 사용자 n8n 웹훅에는 실제 요청을 보내지 않았습니다. n8n을 켜고 사용 안내의 회의록 예제로 확인할 수 있습니다.
