# Streamlit 실행 원리와 화면 출력

## Streamlit과 기본 코드 구조

### Streamlit은 무엇인가요?

Streamlit은 Python 코드만으로 웹 화면을 빠르게 만들 수 있는 프레임워크입니다.
HTML, CSS, JavaScript를 직접 많이 작성하지 않아도 텍스트, 입력창, 버튼, 표, 차트, 파일 업로드, 챗봇 UI를 만들 수 있습니다.

이 과정에서 Streamlit은 아래 역할을 합니다.

```text
사용자 화면
-> 입력값 받기
-> FastAPI 백엔드 호출
-> 응답 결과 표시
-> 로그인 token과 대화 상태 관리
```

중요한 기준은 이것입니다.

```text
Streamlit = 화면과 사용자 상호작용 담당
FastAPI = Supabase, Auth, Gemini, Redis 호출 담당
```

프론트엔드 Streamlit 앱에는 `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `UPSTASH_REDIS_REST_TOKEN` 같은 민감한 값을 넣지 않습니다.

### Streamlit 코드의 기본 구조

Streamlit 앱은 위에서 아래로 실행되는 Python 스크립트입니다.
사용자가 버튼을 누르거나 입력값을 바꾸면 스크립트가 다시 실행됩니다.

```python
import streamlit as st

st.title("AI 서비스 화면")
st.write("Streamlit으로 화면을 만듭니다.")

name = st.text_input("이름")

if st.button("인사하기"):
    st.success(f"{name}님, 안녕하세요!")
```

초보자가 꼭 기억할 점은 다음과 같습니다.

```text
1. Streamlit 파일은 위에서 아래로 다시 실행됩니다.
2. 버튼, 입력창, 선택창 같은 widget은 사용자 상호작용을 만듭니다.
3. 다시 실행되어도 유지해야 하는 값은 st.session_state에 저장합니다.
```

### 화면 출력

가장 자주 쓰는 출력 함수는 아래와 같습니다.

| 기능 | 예시 |
| --- | --- |
| 제목 | `st.title("제목")` |
| 큰 제목 | `st.header("섹션")` |
| 작은 제목 | `st.subheader("소제목")` |
| 일반 출력 | `st.write(data)` |
| Markdown | `st.markdown("**굵게**")` |
| 코드 표시 | `st.code(code, language="python")` |
| 성공 메시지 | `st.success("성공")` |
| 경고 메시지 | `st.warning("확인 필요")` |
| 오류 메시지 | `st.error("오류")` |

`st.write()`는 문자열, 숫자, 리스트, 딕셔너리, DataFrame 등 여러 값을 빠르게 확인할 때 편합니다.
수업 초반에는 `st.write()`로 값을 먼저 확인하고, 이후 표나 차트로 다듬는 흐름이 좋습니다.

### Button과 rerun 이해

Streamlit은 사용자가 widget을 조작할 때 스크립트를 다시 실행합니다.
`st.button()`은 클릭된 순간에만 `True`가 됩니다.
따라서 버튼 클릭 후에도 값을 유지해야 하면 `st.session_state`를 함께 사용합니다.

```python
import streamlit as st

if "count" not in st.session_state:
    st.session_state.count = 0

if st.button("증가"):
    st.session_state.count += 1

st.write("현재 값:", st.session_state.count)
```

수업에서 자주 생기는 문제는 “버튼을 누르면 화면 값이 초기화된다”는 것입니다.
이때는 유지해야 하는 값을 일반 변수에만 두지 말고 `st.session_state`에 넣습니다.

## print와 화면 출력의 차이

### Streamlit 핵심 개념

Streamlit은 Python 코드로 웹 화면을 빠르게 만들 수 있는 프레임워크입니다.

일반적인 웹 개발에서는 HTML, CSS, JavaScript를 따로 작성하는 경우가 많습니다. 하지만 Streamlit은 Python 코드 안에서 `st.title`, `st.write`, `st.text_input` 같은 함수를 호출하면 바로 웹 화면을 만들어 줍니다. 그래서 데이터 분석, 챗봇 화면, 관리자용 대시보드처럼 빠르게 확인해야 하는 화면을 만들 때 유용합니다.

기본 실행 명령은 다음과 같습니다.

```powershell
streamlit run app.py
```

### `print`와 `st.write`의 차이

Python 기초에서 사용한 `print()`는 터미널에 값을 출력합니다. Streamlit에서 사용하는 `st.write()`는 브라우저 화면에 값을 출력합니다.

```python
print("터미널에 출력됩니다.")
st.write("브라우저 화면에 출력됩니다.")
```

Streamlit 앱을 만들 때 사용자가 봐야 하는 내용은 대부분 `st.write`, `st.markdown`, `st.success`, `st.warning` 같은 Streamlit 출력 함수로 표시합니다.

### Streamlit 코드 실행 흐름

Streamlit은 사용자가 입력값을 바꾸거나 버튼을 누르면 Python 파일을 위에서 아래로 다시 실행합니다. 그래서 화면 상태를 유지해야 할 때는 이후 단원에서 `st.session_state`를 사용합니다.

처음에는 다음 흐름만 이해하면 됩니다.

```text
1. Streamlit 라이브러리를 가져옵니다.
2. 화면 제목과 설명을 출력합니다.
3. 사용자의 입력을 받습니다.
4. 입력값을 변수에 저장합니다.
5. 조건문으로 결과 메시지를 결정합니다.
6. 결과를 화면에 출력합니다.
```
