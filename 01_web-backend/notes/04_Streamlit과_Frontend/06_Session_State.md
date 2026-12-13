# Session State와 사용자 입력 상태

## Session State 예시

### Session State

`st.session_state`는 한 사용자의 브라우저 세션 동안 값을 저장하는 공간입니다.
공식 문서에서는 session state를 script rerun 사이에서 변수를 공유하는 방식으로 설명합니다.

03 과정에서는 주로 아래 값을 저장합니다.

```text
access_token
로그인한 사용자 email
대화 메시지 목록
현재 선택된 메뉴
API 호출 결과
```

예시:

```python
import streamlit as st

if "messages" not in st.session_state:
    st.session_state.messages = []

prompt = st.chat_input("메시지를 입력하세요")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])
```

주의할 점:

```text
Session State는 브라우저 탭 또는 세션 기준입니다.
새로고침이나 새 접속 상황에서는 초기화될 수 있습니다.
영구 저장이 필요한 데이터는 백엔드 API를 통해 DB에 저장합니다.
```

## 상태 종류와 인증 흐름

### 핵심 개념

Streamlit은 사용자가 입력하거나 버튼을 누를 때마다 스크립트를 다시 실행합니다. 따라서 화면에서 계속 유지해야 하는 값은 `st.session_state`에 저장합니다.

### 이 단원의 상태 종류

- UI 상태: 입력값, 선택값, 버튼 결과
- 로그인 상태: 사용자 이름, access token, 로그인 여부
- 데이터 상태: 사용자별 조회 결과, 대화 이력
- 캐시 상태: 반복 호출 결과

### 04 단원과 05 단원의 차이

챗봇 인터페이스 단원에서는 챗봇 화면을 먼저 만들고, mock 응답과 간단한 대화 이력 미리보기를 확인합니다.

상태·세션·데이터 단원에서는 같은 화면 흐름을 실제 서비스 상태 관리로 확장합니다. 로그인 token을 저장하고, Authorization header를 붙여 백엔드 API를 호출하고, 사용자별 대화 이력과 서비스 로그를 조회합니다.

### 인증 연동 흐름

```text
로그인 폼 입력
-> FastAPI 로그인 API 호출
-> access token 응답 수신
-> st.session_state에 token 저장
-> Authorization header로 보호된 API 호출
-> 로그아웃 시 token 삭제
```

### 보안 기준

- Supabase service role key는 프론트엔드에 두지 않습니다.
- Gemini API key는 실제 서비스 구조에서 백엔드에 둡니다.
- Streamlit은 백엔드 API 주소인 `API_BASE_URL`을 통해서만 데이터를 요청합니다.

## 초기화와 상태 확인

### 확인 내용

- 버튼을 누를 때마다 count 값이 증가하는가?
- 입력값이 화면 재실행 후에도 유지되는가?
- 초기화 버튼을 누르면 상태값이 비워지는가?
- 상태 초기화 코드가 사용 전에 실행되는가?

### 자주 만나는 오류

- `st.session_state.count`를 초기화하기 전에 사용하면 오류가 발생할 수 있습니다.
- 버튼 클릭 결과를 일반 변수에만 저장하면 다음 실행 때 값이 사라질 수 있습니다.

### 확인 내용

- 저장 버튼을 누른 뒤 입력값이 상태에 반영되는가?
- 필터 적용 전과 후의 상태가 구분되는가?
- `step` 값만으로 화면이 1단계, 2단계, 3단계로 바뀌는가?
- 단계형 입력에서 이전 단계 값이 유지되는가?
- 입력 중 값과 확정 저장된 값의 차이를 설명할 수 있는가?
