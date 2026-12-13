# HTTP와 FastAPI의 역할

## HTTP 기초

### 주요 Method

```text
GET 데이터 조회
POST 데이터 생성
PUT 전체 수정
PATCH 일부 수정
DELETE 삭제
```

### URL 구성

```text
http://127.0.0.1:8000/users/1?active=true
```

- `/users/1`: 경로
- `1`: Path Parameter
- `active=true`: Query Parameter

### 상태 코드

```text
200 OK
201 Created
400 Bad Request
404 Not Found
500 Internal Server Error
```

## FastAPI 이해

### 이 단원에서 먼저 이해할 것

```text
FastAPI:
  Python 함수로 API 주소를 만들 수 있게 해 주는 웹 API 프레임워크입니다.

Endpoint:
  사용자가 호출하는 API 주소입니다. 예를 들어 /health, /users/1 같은 경로입니다.

HTTP Method:
  API 요청의 목적을 나타냅니다. GET은 조회, POST는 생성, PUT은 수정, DELETE는 삭제에 사용합니다.

Request:
  클라이언트가 서버로 보내는 요청입니다. URL, Query Parameter, Path Parameter, JSON Body가 포함될 수 있습니다.

Response:
  서버가 클라이언트에게 돌려주는 응답입니다. 보통 JSON 형태로 반환합니다.

Pydantic:
  요청 데이터와 응답 데이터의 모양을 정하고 검증하는 도구입니다.

Swagger UI:
  FastAPI가 자동으로 만들어 주는 API 테스트 화면입니다. 브라우저에서 /docs로 접속합니다.
```

### 학습 목표

- FastAPI 프로젝트를 만들고 실행할 수 있다.
- HTTP Method, Path Parameter, Query Parameter, Request Body를 이해할 수 있다.
- Pydantic 모델로 요청 데이터를 검증할 수 있다.
- Response Model과 표준 응답 구조를 설계할 수 있다.
- FastAPI의 `Depends`를 사용해 공통 로직을 분리할 수 있다.
- 비동기 엔드포인트와 외부 API 호출 구조를 이해할 수 있다.
- HTTPException, 전역 Exception Handler, Middleware, CORS, Swagger UI, 간단한 테스트 흐름을 익힐 수 있다.
- 메모리 저장소 기반 CRUD API를 만들고 이후 Supabase 저장 구조로 확장할 준비를 할 수 있다.

### API를 만들 때 확인할 기준

API를 구현한 뒤에는 api-design-checklist.md를 기준으로 확인합니다.

```text
1. URL이 명사 중심인가?
   예: /memos, /memos/{memo_id}

2. HTTP Method가 목적에 맞는가?
   조회는 GET, 생성은 POST, 수정은 PUT, 삭제는 DELETE를 사용합니다.

3. 요청 데이터 검증 모델이 있는가?
   Request Body를 받을 때는 Pydantic 모델을 사용합니다.

4. 응답 구조가 일관적인가?
   성공 응답과 오류 응답의 모양이 너무 제각각이면 프론트엔드에서 다루기 어렵습니다.

5. 민감정보가 응답에 포함되지 않는가?
   password, token, service role key 같은 값은 응답에 넣지 않습니다.
```

## API 설계 체크

- [ ] URL이 리소스 중심으로 작성되었는가
- [ ] HTTP Method가 목적에 맞는가
- [ ] 요청 데이터 검증 모델이 있는가
- [ ] 응답 구조가 일관적인가
- [ ] 오류 상황의 상태 코드가 적절한가
- [ ] Swagger UI에서 테스트할 수 있는가
- [ ] 민감 정보가 응답에 포함되지 않는가
