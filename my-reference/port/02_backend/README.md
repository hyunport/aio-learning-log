# FastAPI Backend

| 파일 | 이 파일에서 배우는 내용 |
|---|---|
| `01_fastapi_basics.py` | 하나의 파일에서 경로·쿼리·본문을 처리하는 기본 API |
| `02_request_response.py` | Pydantic을 이용한 요청 검증과 응답 모델 |
| `03_error_handling.py` | HTTP 예외와 예상하지 못한 오류의 구분 |
| `04_async_external_api.py` | 비동기 HTTP 호출과 Timeout 처리 |
| `05_dependency_injection.py` | 공통 의존성을 `Depends`로 주입하는 방법 |
| `06_middleware_cors.py` | Middleware 실행 순서와 CORS 허용 범위 |
| `app/main.py` | 구조화된 애플리케이션의 조립 지점 |
| `app/routers/memos.py` | Create·List·Detail·Update·Delete HTTP 처리 |
| `app/schemas/memo.py` | 생성·수정·응답 데이터 계약의 차이 |
| `app/services/memo.py` | HTTP와 분리된 전체 CRUD 로직 |
| `tests/test_api.py` | 전체 CRUD의 상태 코드와 응답 구조 테스트 |

```powershell
cd port/02_backend
uvicorn app.main:app --reload
pytest tests -q
```

숫자로 시작하는 학습 폴더이므로 해당 폴더로 이동한 뒤 실행합니다.

## CRUD와 HTTP 메서드

| 작업 | 메서드 | 경로 | 성공 상태 |
|---|---|---|---|
| 생성 | `POST` | `/memos` | `201` |
| 목록 | `GET` | `/memos` | `200` |
| 단건 조회 | `GET` | `/memos/{id}` | `200` |
| 수정 | `PATCH` | `/memos/{id}` | `200` |
| 삭제 | `DELETE` | `/memos/{id}` | `204` |

수정은 일부 필드만 보낼 수 있도록 생성 모델과 별도의 `MemoUpdate`를 사용합니다.
