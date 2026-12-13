# FastAPI 구조와 Uvicorn 실행 원리

## 프로젝트 역할 분리

처음에는 `main.py` 하나로 시작합니다.

```text
project
└─ main.py
```

하지만 기능이 늘어나면 파일을 역할별로 나누는 것이 좋습니다.

```text
app
├─ main.py
├─ routers
│  └─ memo_router.py
├─ schemas
│  └─ memo_schema.py
└─ services
   └─ memo_service.py

tests
└─ test_memo_api.py
```

### 폴더 역할

```text
main.py:
  FastAPI 앱을 만들고 서버의 시작점을 담당합니다.

routers:
  /memos, /users 같은 API 주소를 기능별로 나누어 둡니다.

schemas:
  Pydantic 모델을 둡니다. 요청 데이터와 응답 데이터의 모양을 정의합니다.

services:
  실제 처리 로직을 둡니다. 예를 들어 메모 생성, 질문 검증, 외부 API 호출 같은 작업입니다.

tests:
  API가 예상대로 동작하는지 확인하는 테스트 코드를 둡니다.
```

### 이 단원에서는 어디까지 하나요?

이번 첫 단원에서는 `main.py` 하나로 시작합니다.

```text
main.py
-> app = FastAPI()
-> @app.get("/")
-> @app.get("/health")
```

라우터, 스키마, 서비스 분리는 이후 Request Body, Pydantic, CRUD API를 배우면서 천천히 확장합니다.

## Uvicorn 명령의 의미

### 기본 실행 명령

`main.py`가 있는 폴더에서 실행합니다.

```powershell
uvicorn main:app --reload
# 위 명령에서 오류가 나면 아래처럼 실행합니다.
python -m uvicorn main:app --reload
```

### 명령 구조

```text
uvicorn main:app --reload
# 위 명령에서 오류가 나면 아래처럼 실행합니다.
python -m uvicorn main:app --reload
        ---- ---
         |    |
         |    └─ main.py 안에 있는 app 변수
         └──── main.py 파일
```

### 실행 위치가 중요한 이유

아래 명령은 `main.py`가 있는 폴더에서 실행해야 합니다.

```powershell
uvicorn main:app --reload
# 위 명령에서 오류가 나면 아래처럼 실행합니다.
python -m uvicorn main:app --reload
```

다른 폴더에서 실행하면 `main.py`를 찾지 못해 아래와 같은 오류가 날 수 있습니다.

```text
Error loading ASGI app
```

### 포트 변경

기본 포트 `8000`이 이미 사용 중이면 다른 포트로 실행합니다.

```powershell
uvicorn main:app --reload --port 8001
# 위 명령에서 오류가 나면 아래처럼 실행합니다.
python -m uvicorn main:app --reload --port 8001
```

이 경우 접속 주소도 바뀝니다.

```text
http://127.0.0.1:8001/docs
```

### 서버 종료

서버를 실행한 터미널에서 아래 키를 누릅니다.

```text
Ctrl + C
```

### 파일명 주의

`01_hello-fastapi.py`처럼 하이픈(`-`)이 들어간 파일도 수업에서는 `uvicorn 파일명:app` 형태를 확인합니다. 다만 실제 프로젝트에서는 import 경로를 단순하게 유지하기 위해 `main.py`, `app.py`, `server.py`처럼 단순한 파일명을 권장합니다.

## 핵심 코드

### 핵심 코드 설명

```python
from fastapi import FastAPI
```

FastAPI 클래스를 가져옵니다.

```python
app = FastAPI()
```

API 서버 객체를 만듭니다. `uvicorn main:app --reload`에서 `app`이 바로 이 변수입니다.

```python
@app.get("/health")
def health_check():
    return {"status": "ok"}
```

`GET /health` 주소를 만들고, 서버 상태를 JSON으로 반환합니다.

## 실습에 설명된 역할 분리

### 역할 분리 기준

| 위치 | 역할 |
| --- | --- |
| `app/main.py` | FastAPI 앱 생성, router 등록 |
| `app/routers/memo_router.py` | API 경로, HTTP Method, 상태 코드 |
| `app/schemas/memo_schema.py` | Pydantic 요청/응답 모델 |
| `app/services/memo_service.py` | 메모 저장, 조회, 검색 같은 실제 처리 로직 |
| `tests/test_memo_api.py` | TestClient 기반 API 동작 확인 |
