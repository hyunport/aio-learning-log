# HTTP 오류 처리와 API 테스트

## 예외와 상태 코드

### 확인할 것

- 없는 데이터를 요청했을 때 404가 반환되는가?
- 잘못된 요청 조건에서 400이 반환되는가?
- CORS 허용 origin을 코드에서 확인할 수 있는가?
- TestClient로 `/health`, `/messages`를 코드에서 호출할 수 있는가?
- `Depends`를 통해 현재 사용자 정보를 공통으로 가져올 수 있는가?
- 전역 예외 처리기가 오류 응답 형식을 일관되게 만들어 주는가?

### 핵심 개념

| 개념 | 의미 | 수업 예시 |
| --- | --- | --- |
| `HTTPException` | 특정 상황에서 의도적으로 HTTP 오류를 반환합니다. | 없는 상품을 요청하면 404를 반환합니다. |
| `Depends` | 여러 API에서 반복되는 공통 로직을 함수로 분리합니다. | 토큰을 확인하고 현재 사용자 정보를 가져옵니다. |
| Exception Handler | 예상한 오류를 같은 형식의 JSON 응답으로 바꿉니다. | 비즈니스 오류를 `error_code`, `message` 형태로 반환합니다. |
| Middleware | 모든 요청과 응답 사이에 공통 처리를 끼워 넣습니다. | 요청 처리 시간을 헤더에 추가합니다. |
| CORS | 브라우저가 다른 주소의 API를 호출할 수 있도록 허용합니다. | Streamlit 또는 프론트엔드 화면에서 FastAPI를 호출합니다. |

### 자주 보는 HTTP 상태 코드

| 상태 코드 | 이름 | 의미 | 이 단원에서 확인하는 예 |
| --- | --- | --- | --- |
| 200 | OK | 요청이 정상 처리되었습니다. | `/health`, `/items/1` 조회 성공 |
| 201 | Created | 새 데이터가 생성되었습니다. | 이후 POST 생성 API에서 사용 |
| 400 | Bad Request | 요청 조건이 잘못되었습니다. | 무료 상품 구매 요청처럼 서비스 규칙에 맞지 않는 요청 |
| 404 | Not Found | 요청한 데이터를 찾을 수 없습니다. | `/items/999`처럼 없는 id 조회 |
| 422 | Unprocessable Entity | 요청 JSON이 Pydantic 모델의 검증 조건과 맞지 않습니다. | 필수 필드 누락, 빈 문자열, 잘못된 타입 |
| 500 | Internal Server Error | 서버 내부에서 예상하지 못한 오류가 발생했습니다. | 처리하지 못한 예외 |

## Swagger와 Postman 비교

### Swagger UI와 Postman 차이

Swagger UI와 Postman은 모두 API를 테스트하는 도구입니다. 다만 사용하는 상황이 조금 다릅니다.

| 구분 | Swagger UI | Postman |
| --- | --- | --- |
| 실행 방식 | FastAPI 서버를 실행하면 `/docs`에서 자동으로 열립니다. | 별도 프로그램을 설치해서 사용합니다. |
| 준비 난이도 | 설치가 필요 없어 초보자가 바로 사용하기 쉽습니다. | 설치와 기본 사용법을 먼저 익혀야 합니다. |
| API 목록 확인 | FastAPI 코드 기준으로 API 목록과 요청 모델이 자동 표시됩니다. | 직접 URL, Method, Body를 입력하거나 Collection을 만들어야 합니다. |
| 요청 테스트 | `Try it out`으로 빠르게 테스트할 수 있습니다. | 여러 요청을 저장하고 반복 테스트하기 좋습니다. |
| 협업/문서화 | 현재 서버의 API 구조를 확인하는 데 좋습니다. | 팀 단위 API 모음, 환경 변수, 테스트 케이스 관리에 좋습니다. |
| 수업에서의 역할 | FastAPI를 처음 배울 때 기본 테스트 도구로 사용합니다. | API 테스트를 더 체계적으로 저장하고 반복할 때 선택적으로 사용합니다. |

### 장단점

Swagger UI의 장점:

- FastAPI가 자동으로 만들어 주므로 별도 설치가 필요 없습니다.
- 요청 Body 예시와 Pydantic 검증 구조를 바로 확인할 수 있습니다.
- 초보자가 API 주소, Method, status code를 처음 익히기에 좋습니다.

Swagger UI의 단점:

- 테스트 요청을 프로젝트별로 저장하고 관리하기에는 제한적입니다.
- 여러 환경의 API 주소를 바꿔 가며 테스트하기에는 불편할 수 있습니다.
- 팀 협업용 API Collection 관리에는 Postman이 더 적합합니다.

Postman의 장점:

- 요청을 Collection으로 저장해 반복 테스트할 수 있습니다.
- 개발, 테스트, 배포 환경별 URL과 token을 변수로 관리하기 좋습니다.
- 팀 프로젝트에서 API 테스트 결과를 공유하기 쉽습니다.

Postman의 단점:

- 별도 설치가 필요합니다.
- 초보자는 Method, URL, Header, Body 설정을 직접 해야 해서 처음에는 헷갈릴 수 있습니다.
- FastAPI 코드에서 자동 생성되는 문서와 항상 동기화되는 것은 아니므로, API가 바뀌면 요청도 직접 수정해야 합니다.

## 개발 환경 오류

### ModuleNotFoundError: No module named 'fastapi'

FastAPI가 설치되지 않은 상태입니다.

```powershell
pip install fastapi uvicorn
```

### Error loading ASGI app

`uvicorn main:app --reload`에서 파일명 또는 변수명이 맞지 않을 때 발생합니다.

확인할 것:

- 파일명이 `main.py`인가
- FastAPI 인스턴스 이름이 `app`인가
- 현재 위치가 `main.py`가 있는 폴더인가

### 422 Unprocessable Entity

요청 데이터가 Pydantic 모델과 맞지 않을 때 발생합니다.

확인할 것:

- 필수 필드를 보냈는가
- 숫자/문자열 타입이 맞는가
- JSON 형식이 올바른가

## 실습 해설의 오류 구분

### 오류 구분

| 상황 | 상태 코드 | 이유 |
|---|---|---|
| `POST /ai/missing` | 404 | 해당 URL의 endpoint가 없습니다. |
| 브라우저 주소창에서 `/ai/chat` 접속 | 405 | `/ai/chat`은 POST endpoint인데 브라우저 주소창은 GET으로 호출합니다. |
| `{"message": ""}` | 422 | `min_length=1` 조건을 통과하지 못합니다. |
| `{"text": "hello"}` | 422 | Pydantic 모델은 `message` 필드를 요구합니다. |
