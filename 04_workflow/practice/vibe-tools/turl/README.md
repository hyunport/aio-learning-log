# TURL 사용 안내

Textual 터미널 화면에서 URL과 본문을 입력하고, 별도 `curl` 프로세스로 HTTP 요청을 보내는 도구입니다. 화면의 기본 언어는 영어입니다.

## 준비와 실행

Python 3.11 이상, uv, curl이 필요합니다. `turl` 폴더에서 실행하세요.

```bash
cd /home/playdataport5325/aio-01d4-stu/Last3Mon/66/turl
uv sync
uv run turl
```

`uv run python -m turl`로도 실행할 수 있습니다.

## 화면 사용법

1. URL에 `http://` 또는 `https://` 주소를 입력합니다.
2. GET, POST, PUT, DELETE 중 메서드를 선택합니다. 키보드로는 Tab으로 메서드 영역에 이동한 뒤 방향키와 Space로 선택합니다.
3. JSON을 보낼 때는 Send JSON을 켭니다. `Content-Type: application/json` 헤더를 추가하고, 입력한 본문의 JSON 문법을 검사합니다.
4. Body에 요청 본문을 입력하거나 붙여넣습니다. 본문 줄바꿈은 Ctrl+J를 사용합니다.
5. Enter 또는 Send request 버튼으로 실행합니다.
6. Response에서 응답 헤더·본문·HTTP 상태 코드·소요 시간을 확인합니다.

Tab / Shift+Tab으로 입력 항목을 이동하고 Ctrl+Q로 종료합니다. 요청 중에는 중복 실행을 막고, 화면은 계속 조작할 수 있습니다. 응답은 읽기 전용이며 스크롤과 선택·복사를 지원합니다.

## 회의록 웹훅 예제

URL은 `http://localhost:5678/webhook/66-agy`, 메서드는 POST로 선택하고 Send JSON을 켠 뒤 아래 본문을 붙여넣으세요. n8n 웹훅이 해당 주소에서 요청을 받을 수 있는 상태여야 합니다.

```json
{
  "title": "주간 팀 회의",
  "notes": "참석: 김민지, 이준호, 박서연. 1) 신규 고객 문의 응답 템플릿을 이준호가 금요일까지 정리한다. 2) 박서연은 다음 주 월요일까지 VPN 장애 보고서를 작성한다. 3) 서버 점검 일정은 김민지가 오늘 중 공지한다. 4) 회의실 예약 규칙 개선은 담당자를 다음 회의에서 정한다. 다음 회의는 10월 23일"
}
```

## 요청 처리 방식

- 입력한 본문이 있으면 메서드와 관계없이 UTF-8 바이트 그대로 전송합니다. JSON 토글을 끄면 curl의 기본 본문 Content-Type 동작을 따릅니다.
- 연결 제한 시간은 10초, 전체 요청 제한 시간은 60초입니다.
- HTTP 4xx/5xx도 응답 헤더와 본문을 표시합니다. Completed는 curl 전송 완료를 의미하며 HTTP 성공 여부는 HTTP status에서 확인합니다.
- curl 실행 실패와 연결 오류는 결과창에 표시합니다.
- 리다이렉트는 자동으로 따라가지 않습니다. 바이너리 응답은 텍스트로 표시하며 디코딩할 수 없는 바이트는 대체 문자로 표시합니다.
- 명령 셸을 거치지 않고 인자를 분리해 curl을 실행합니다. 사용자 curl 설정 파일은 읽지 않습니다.

## 검증

```bash
uv run pytest -q
```

로컬 HTTP 서버를 이용한 실제 curl 요청과 Textual의 화면 테스트를 수행합니다. 테스트는 외부 API나 n8n에 요청하지 않습니다.

## 구성

- `src/turl/app.py`: 화면, 키보드 조작, 비동기 작업
- `src/turl/client.py`: 입력 검증과 curl 프로세스 실행
- `tests/test_turl.py`: 요청 및 화면 동작 검증
- `Doc/TODO.md`: 원본 요구사항
- `VIBE-WORK/261016/`: 실행계획과 구현 결과

## 참고 문서

- [Textual 키 입력과 우선 키 바인딩](https://textual.textualize.io/guide/input/)
- [Textual TextArea](https://textual.textualize.io/widgets/text_area/)
