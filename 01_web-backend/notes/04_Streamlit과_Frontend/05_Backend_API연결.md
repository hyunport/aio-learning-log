# Frontend와 Backend API 연결

## 프론트엔드와 백엔드 책임

### 프론트엔드와 백엔드 역할

03 과정에서는 백엔드를 단계별로 다르게 사용합니다.

| 구분 | 역할 |
| --- | --- |
| 샘플 백엔드 | API 호출, 로딩, 오류 처리를 연습합니다. |
| 챗봇 샘플 백엔드 | `/api/chat/mock`, `/api/chat/gemini`으로 챗봇 UI 연동을 연습합니다. |
| 02 과정 백엔드 | Supabase, Auth, Gemini가 포함된 실제 백엔드 흐름을 연결합니다. |
| `backend_mock` | 최종 프론트 UX를 끊기지 않게 완성하기 위한 필수 제공 백엔드입니다. |
| `backend_service` | Supabase/Gemini/Upstash/Render 배포를 연결하는 선택/심화 백엔드입니다. |

기본 호출 흐름은 다음과 같습니다.

```text
사용자
-> Streamlit 화면
-> API_BASE_URL 기준 httpx 요청
-> FastAPI 백엔드
-> 필요 시 Gemini/Supabase/Auth 처리
-> JSON 응답
-> Streamlit 화면 표시
```

프론트엔드는 Supabase `service_role` key, Gemini API key, OpenAI API key, Upstash token을 직접 가지지 않습니다. 이런 값은 백엔드 `.env`에서 관리합니다.

## API 연결 흐름과 주요 개념

### 기본 흐름

```text
사용자 입력
-> Streamlit 버튼 클릭
-> httpx로 API 요청
-> FastAPI에서 JSON 응답 반환
-> Streamlit 화면에 결과 출력
```

### 주요 개념

- `GET`: 서버에서 데이터를 조회할 때 사용합니다.
- `POST`: 서버에 데이터를 보낼 때 사용합니다.
- `JSON`: 프론트엔드와 백엔드가 주고받는 대표적인 데이터 형식입니다.
- `status code`: 요청 성공 또는 실패 상태를 나타내는 숫자입니다.
- `timeout`: 서버 응답을 기다릴 최대 시간입니다.
- `payload`: POST 요청으로 백엔드에 보내는 JSON 데이터입니다.

### GET 요청과 POST 요청

GET 요청은 보통 서버에서 값을 가져올 때 사용합니다.

```text
GET /health
GET /api/courses
```

POST 요청은 보통 사용자가 입력한 값을 서버로 보낼 때 사용합니다.

```text
POST /api/message
POST /api/score-feedback
```

### API 주소 관리

프론트엔드 코드에서 API 주소를 여러 곳에 직접 쓰면 나중에 수정하기 어렵습니다. 그래서 보통 기본 주소를 변수로 분리합니다.

```python
API_BASE_URL = "http://127.0.0.1:8000"
```

실제 백엔드 주소가 바뀌면 이 값만 바꾸면 됩니다.

### 자주 확인할 것

- 백엔드 서버가 실행 중인가?
- API 주소가 정확한가?
- 요청 method가 GET인지 POST인지 맞는가?
- JSON key 이름이 백엔드 모델과 일치하는가?
- 응답 status code가 200인지 확인했는가?
- 응답 JSON에 화면에서 사용할 key가 있는가?

### 오류 처리 기준

프론트엔드에서는 오류를 그대로 터미널에만 두지 않고, 사용자가 이해할 수 있는 문장으로 화면에 표시해야 합니다.

```text
서버가 꺼져 있음
-> "백엔드 서버에 연결할 수 없습니다."

응답이 너무 오래 걸림
-> "요청 시간이 초과되었습니다."

응답 key가 없음
-> "응답 형식이 예상과 다릅니다."
```

이 기준은 이후 챗봇 UI와 서비스 로그 화면에서도 그대로 사용됩니다.

## 호출과 로딩·오류 예시

### API 호출

03 과정에서 Streamlit은 FastAPI 백엔드를 호출합니다.
프론트엔드는 `API_BASE_URL`만 알고, 실제 Supabase/Gemini 처리는 백엔드가 담당합니다.

```python
import os
import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

if st.button("서버 상태 확인"):
    try:
        response = httpx.get(f"{API_BASE_URL}/health", timeout=5)
        response.raise_for_status()
        st.success(response.json())
    except httpx.HTTPError as error:
        st.error(f"백엔드 연결 실패: {error}")
```

로그인 후 보호된 API를 호출할 때는 Authorization header를 사용합니다.

```python
headers = {
    "Authorization": f"Bearer {st.session_state.access_token}",
}

response = httpx.get(f"{API_BASE_URL}/me", headers=headers, timeout=5)
```

### 로딩과 오류 처리

API 호출은 실패할 수 있습니다.
백엔드가 꺼져 있거나, 주소가 틀렸거나, token이 없거나, 네트워크가 느릴 수 있습니다.

Streamlit 화면에서는 아래처럼 사용자에게 현재 상태를 보여 줍니다.

```python
import httpx
import streamlit as st

with st.spinner("AI 응답을 기다리는 중입니다..."):
    try:
        response = httpx.post("http://127.0.0.1:8000/ai/chat", json={"message": "안녕"}, timeout=10)
        response.raise_for_status()
        st.success("응답을 받았습니다.")
        st.write(response.json())
    except httpx.ConnectError:
        st.error("백엔드 서버에 연결할 수 없습니다. FastAPI 서버가 실행 중인지 확인하세요.")
    except httpx.HTTPStatusError as error:
        st.error(f"API 오류: {error.response.status_code}")
    except httpx.TimeoutException:
        st.error("요청 시간이 초과되었습니다.")
```

초보자 실습에서는 오류를 숨기지 말고, 화면에 무엇을 확인해야 하는지 보여 주는 것이 좋습니다.

## 구분할 대상

### 직접 꼭 구분해야 할 것

- Streamlit은 화면을 담당합니다.
- FastAPI는 요청을 받고 JSON 응답을 반환합니다.
- Supabase는 사용자, 대화, 로그 같은 오래 보관할 데이터를 저장합니다.
- 이 단원의 샘플 백엔드는 Supabase에 저장하지 않습니다.
- Docker 실행은 이 단원에서 하지 않고 멀티 에이전트 운영 과정에서 배웁니다.
- 이 단원에서의 실시간 표시는 로딩, 상태 메시지, 응답 검증 중심입니다. SSE 기반 응답 스트리밍은 AI 서비스 미니 프로젝트 과정에서 통합 실습으로 다룹니다.
