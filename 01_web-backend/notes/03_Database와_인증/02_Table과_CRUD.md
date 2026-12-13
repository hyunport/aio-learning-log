# Table·CRUD·SQL·Supabase Python 호출

## 테이블과 CRUD 해설

### 컬럼 설명

| 컬럼 | 타입 | 의미 |
| --- | --- | --- |
| `id` | `uuid` | 각 메모를 구분하는 고유 ID입니다. |
| `title` | `text` | 메모 제목입니다. |
| `content` | `text` | 메모 내용입니다. |
| `created_at` | `timestamptz` | 데이터가 생성된 시간입니다. |

`id`는 직접 입력하지 않아도 Supabase/PostgreSQL이 자동으로 만들어 줍니다. `created_at`도 `now()` 기본값 덕분에 자동으로 현재 시간이 들어갑니다.

### CRUD와 SQL 대응 관계

| Supabase Python 코드 | SQL 관점 | 의미 |
| --- | --- | --- |
| `.insert({...})` | `insert into` | 새 데이터를 저장합니다. |
| `.select("*")` | `select` | 저장된 데이터를 조회합니다. |
| `.update({...}).eq("id", note_id)` | `update ... where` | 특정 데이터를 수정합니다. |
| `.delete().eq("id", note_id)` | `delete ... where` | 특정 데이터를 삭제합니다. |

중요한 기준은 조건입니다.

```python
.eq("id", note_id)
```

수정과 삭제를 할 때 조건을 빠뜨리면 의도하지 않은 여러 데이터가 바뀔 수 있습니다. 초보 단계에서는 “update/delete에는 조건이 거의 항상 필요하다”라고 기억하면 좋습니다.

### Supabase Python 코드 읽는 법

Supabase Python client 코드는 보통 아래처럼 여러 메서드를 이어 붙여 작성합니다.

```python
result = (
    supabase.table("learning_notes")
    .select("*")
    .eq("id", note_id)
    .execute()
)
```

위 코드는 아래 순서로 읽습니다.

```text
learning_notes 테이블에서
모든 컬럼을 조회하되
id가 note_id와 같은 행만 대상으로 하고
그 요청을 실제로 실행한다
```

#### 기본 구조

| 코드 | 의미 |
| --- | --- |
| `supabase.table("learning_notes")` | 작업할 테이블을 선택합니다. |
| `.insert({...})` | 새 행(row)을 추가합니다. |
| `.select("*")` | 행을 조회합니다. `*`는 모든 컬럼을 뜻합니다. |
| `.update({...})` | 기존 행의 값을 수정합니다. |
| `.delete()` | 행을 삭제합니다. |
| `.eq("id", note_id)` | `id` 컬럼 값이 `note_id`와 같은 행만 대상으로 합니다. |
| `.order("created_at", desc=True)` | `created_at` 기준으로 정렬합니다. `desc=True`는 최신순입니다. |
| `.limit(5)` | 최대 5개만 가져옵니다. |
| `.execute()` | 앞에서 만든 요청을 실제 Supabase에 보냅니다. |

`execute()`를 호출하기 전까지는 “요청을 어떻게 보낼지”를 조립하는 단계라고 생각하면 됩니다.

#### 생성 insert

```python
result = (
    supabase.table("learning_notes")
    .insert(
        {
            "title": "Supabase create practice",
            "content": "새 메모를 저장합니다.",
        }
    )
    .execute()
)
```

```text
learning_notes 테이블에
title, content 값을 가진 새 행을 추가한다
```

`insert()` 안의 딕셔너리 key는 테이블 컬럼명과 같아야 합니다.

#### 전체 조회 select

```python
result = (
    supabase.table("learning_notes")
    .select("*")
    .order("created_at", desc=True)
    .execute()
)
```

```text
learning_notes 테이블에서
모든 컬럼을 조회하고
created_at 기준 최신순으로 정렬한다
```

데이터가 너무 많을 수 있으면 `.limit(10)`처럼 개수를 제한할 수 있습니다.

```python
result = (
    supabase.table("learning_notes")
    .select("*")
    .order("created_at", desc=True)
    .limit(10)
    .execute()
)
```

#### 하나만 조회 eq

```python
result = (
    supabase.table("learning_notes")
    .select("*")
    .eq("id", "4a255696-36a6-4f44-a2ec-1d00fa7c982f")
    .execute()
)
```

```text
learning_notes 테이블에서
id가 4a255696-36a6-4f44-a2ec-1d00fa7c982f인 행만 조회한다
```

실제 코드에서는 id를 직접 적기보다 변수로 넣는 경우가 많습니다.

```python
result = (
    supabase.table("learning_notes")
    .select("*")
    .eq("id", note_id)
    .execute()
)
```

#### 수정 update

```python
updated_result = (
    supabase.table("learning_notes")
    .update(
        {
            "title": "Supabase update practice - updated",
            "content": "04_update_learning_note.py에서 수정한 내용입니다.",
        }
    )
    .eq("id", note_id)
    .execute()
)
```

```text
learning_notes 테이블에서
id가 note_id와 같은 행을 찾아
title과 content 값을 수정한다
```

`update()`를 사용할 때는 보통 `.eq(...)` 같은 조건을 함께 붙입니다. 조건 없이 수정하면 여러 행이 한꺼번에 바뀔 수 있습니다.

#### 삭제 delete

```python
result = (
    supabase.table("learning_notes")
    .delete()
    .eq("id", note_id)
    .execute()
)
```

```text
learning_notes 테이블에서
id가 note_id와 같은 행을 삭제한다
```

`delete()`도 반드시 조건을 붙이는 습관을 들이는 것이 좋습니다.

#### 결과 확인 result.data

Supabase 요청 결과는 보통 `result.data`에서 확인합니다.

```python
print(result.data)
```

조회 결과가 있으면 리스트 형태로 데이터가 들어 있습니다.

```python
if not result.data:
    print("조회 결과가 없습니다.")
else:
    first_note = result.data[0]
    print(first_note["title"])
```

한 개만 조회하더라도 `result.data`는 보통 리스트이므로 첫 번째 값을 사용할 때는 `result.data[0]`처럼 접근합니다.

### service role key 주의

이 예제는 Python 백엔드 코드에서 실행하므로 `SUPABASE_SERVICE_ROLE_KEY`를 사용합니다.

```text
service role key는 강한 권한을 가진 서버용 key입니다.
Streamlit 화면, 브라우저 코드, GitHub 저장소에 노출하면 안 됩니다.
```

프론트엔드나 사용자 화면에서 Supabase를 직접 사용할 때는 RLS 정책과 anon key를 함께 사용해야 합니다. 이 내용은 Auth와 RLS 단원에서 다시 다룹니다.

### 이후 확장

`learning_notes`로 CRUD 흐름을 이해한 뒤, 이후 챕터에서 다음 테이블로 확장합니다.

| 테이블 | 용도 |
| --- | --- |
| `conversations` | 대화 세션 |
| `messages` | 사용자/AI 메시지 |
| `service_logs` | 서비스 실행 로그 |

## FastAPI 연결 흐름

### 전체 흐름

```text
사용자 또는 Swagger UI
-> FastAPI endpoint
-> Pydantic 요청 검증
-> Supabase client
-> learning_notes 테이블
-> JSON 응답 반환
```

이 과정에서는 Docker PostgreSQL을 사용하지 않습니다. 데이터베이스는 Supabase managed PostgreSQL을 사용합니다.

### 제공 endpoint

| Method | URL | 설명 |
| --- | --- | --- |
| GET | `/health` | 서버와 Supabase 환경 변수 상태를 확인합니다. |
| GET | `/notes` | 최근 학습 메모 목록을 조회합니다. |
| GET | `/notes/{note_id}` | 학습 메모 1개를 id로 조회합니다. |
| POST | `/notes` | 새 학습 메모를 저장합니다. |
| PUT | `/notes/{note_id}` | 기존 학습 메모의 title/content를 수정합니다. |
| DELETE | `/notes/{note_id}` | 학습 메모를 삭제합니다. |

### service role key 주의

이 예제는 백엔드 서버 코드입니다. 따라서 `SUPABASE_SERVICE_ROLE_KEY`를 사용합니다.

```text
service role key는 강한 권한을 가진 서버용 key입니다.
브라우저, Streamlit 화면, GitHub 저장소에 노출하면 안 됩니다.
```

프론트엔드에서 직접 Supabase를 사용할 때는 anon key와 RLS 정책을 함께 사용합니다. 이 내용은 Auth와 RLS 단원에서 다룹니다.

### 자주 만나는 문제

#### 500 Supabase environment values are missing

`.env`에 `SUPABASE_URL` 또는 `SUPABASE_SERVICE_ROLE_KEY`가 없거나 예시 값으로 남아 있을 수 있습니다.


`.env` 파일을 열어 `SUPABASE_URL`과 `SUPABASE_SERVICE_ROLE_KEY`가 실제 값인지 확인합니다.

#### relation learning_notes does not exist

Supabase SQL Editor에서 `learning_notes` 테이블 생성 SQL을 먼저 실행해야 합니다.

#### 404 Note not found

조회, 수정, 삭제하려는 `note_id`가 실제 테이블에 없을 때 발생합니다. `GET /notes`로 현재 존재하는 id를 먼저 확인합니다.

## 없어진 데이터의 처리 위치

### 없는 노트는 어디서 처리하나요?

서비스는 DB에 데이터가 없으면 `None`(삭제는 `False`)만 반환합니다. 서비스는 HTTP를 알 필요가 없습니다.

```text
service: 노트 없음 → None 반환
router:  None 확인 → HTTP 404 응답
```

따라서 `GET`, `PUT`, `DELETE /notes/{note_id}`에서 없는 ID를 요청하면 라우터가 `404 Not Found`와 `{"detail": "Note not found"}`를 반환합니다.

Supabase 연결 정보가 없거나 DB 요청 자체가 실패한 경우는 데이터 없음과 다른 서버 문제입니다. 이 입문 예제에서는 오류를 숨기지 않고 FastAPI의 기본 500 오류로 확인합니다. 실제 서비스에서는 이후 공통 예외 핸들러와 로그를 추가해 별도로 다룹니다.
