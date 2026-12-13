# 입력 Widget·Button·Form

## Widget과 Forms

### 입력 Widget

사용자 입력을 받는 대표 widget은 아래와 같습니다.

| 기능 | 예시 |
| --- | --- |
| 한 줄 텍스트 | `st.text_input("질문")` |
| 여러 줄 텍스트 | `st.text_area("내용")` |
| 숫자 입력 | `st.number_input("나이")` |
| 선택 박스 | `st.selectbox("모델", options)` |
| 다중 선택 | `st.multiselect("태그", options)` |
| 체크박스 | `st.checkbox("동의")` |
| 버튼 | `st.button("실행")` |
| 파일 업로드 | `st.file_uploader("파일 선택")` |

예시:

```python
import streamlit as st

question = st.text_area("AI에게 물어볼 질문")
model = st.selectbox("모델 선택", ["mock", "gemini"])

if st.button("질문 보내기"):
    if not question.strip():
        st.warning("질문을 입력하세요.")
    else:
        st.write({"model": model, "question": question})
```

### Forms

입력창이 여러 개 있을 때, 값이 바뀔 때마다 앱이 다시 실행되면 불편할 수 있습니다.
이때 `st.form()`을 사용하면 여러 입력을 모아 제출 버튼을 눌렀을 때 한 번에 처리할 수 있습니다.

```python
import streamlit as st

with st.form("profile_form"):
    name = st.text_input("이름")
    email = st.text_input("이메일")
    submitted = st.form_submit_button("저장")

if submitted:
    st.success(f"{name} / {email} 저장 요청")
```

로그인, 회원가입, 설정 저장처럼 여러 값을 한 번에 보내는 화면은 `form`으로 만드는 것이 좋습니다.

## UI 컴포넌트와 버튼·폼 비교

### 핵심 UI 컴포넌트

Streamlit 컴포넌트는 사용자의 행동을 Python 변수로 바꿔 주는 도구입니다. 사용자가 클릭하거나 입력하거나 선택하면, 그 값이 코드 안에서 조건문, 필터, 출력 문구에 사용됩니다.

- `st.button()`: 버튼 클릭 이벤트를 처리합니다.
- `st.checkbox()`: 참/거짓 선택을 받습니다.
- `st.slider()`: 숫자 범위 입력을 받습니다.
- `st.form()`: 여러 입력값을 한 번에 제출합니다.
- `st.form_submit_button()`: 폼 안의 입력값을 제출하는 버튼입니다.
- `st.dataframe()`: 스크롤 가능한 표를 표시합니다.
- `st.table()`: 정적인 표를 표시합니다.
- `st.line_chart()`: 선 그래프를 표시합니다.
- `st.bar_chart()`: 막대 그래프를 표시합니다.
- `st.file_uploader()`: 파일 업로드 입력을 받습니다.
- `st.metric()`: 핵심 숫자나 상태값을 카드처럼 표시합니다.

### 버튼과 폼의 차이

버튼은 한 가지 행동을 바로 실행할 때 사용합니다.

```text
버튼 클릭
-> 바로 결과 표시
```

폼은 여러 입력값을 먼저 작성한 뒤 한 번에 제출할 때 사용합니다.

```text
이름 입력
관심 분야 선택
의견 작성
-> 제출 버튼 클릭
-> 결과 표시
```

사용자 질문, 검색 조건, 필터 조건처럼 여러 값을 모아 처리해야 할 때는 폼이 더 적합합니다.

## 입출력 확인 기준

### 확인할 내용

- 입력값을 바꾸면 출력 문장이 바뀌는가?
- 빈 입력값을 어떻게 처리하는지 설명할 수 있는가?
- 선택 입력과 숫자 입력의 반환값 타입을 구분할 수 있는가?
- `imgs` 폴더의 이미지가 Streamlit 화면에 정상적으로 출력되는가?
- 입력 영역과 결과 영역이 화면에서 자연스럽게 구분되는가?

### 확인할 내용

- 버튼 클릭 후 결과가 표시되는가?
- 체크박스 값이 `True` 또는 `False`로 처리되는가?
- 슬라이더 값으로 조건문을 만들 수 있는가?
- 폼 제출 전과 제출 후의 화면 흐름을 구분할 수 있는가?
- 입력 컴포넌트와 결과 출력 영역이 화면에서 분리되어 있는가?
- 이미지 업로드 후 미리보기가 표시되는가?
- 일반 파일 업로드 후 파일 정보와 텍스트 미리보기가 표시되는가?
