# Multipage와 Tabs 구조 비교

## 페이지 구성 예시

### Multipage app

Streamlit은 여러 페이지 앱을 만들 수 있습니다.
공식 문서에서는 `st.Page`와 `st.navigation`을 선호 방식으로 설명하며, 간단한 경우 `pages/` 디렉토리 방식도 사용할 수 있습니다.

03 과정 초보자 실습에서는 처음부터 multipage 구조를 강제하지 않습니다.
대신 최종 프로젝트에서 화면이 커질 때 아래처럼 나누는 것을 고려합니다.

```text
app.py
pages/
  01_Login.py
  02_Chat.py
  03_History.py
  04_Service_Logs.py
```

처음에는 한 파일에서 완성하고, 코드가 길어질 때 페이지 분리를 선택 확장으로 진행합니다.

## Navigation과 팀 개발

### navigation 구조에서 화면을 개발하는 방법

Streamlit 멀티페이지 앱은 항상 `app.py`로 실행합니다.

```powershell
streamlit run .\app.py
```

그 다음 브라우저 왼쪽 메뉴에서 개발 중인 화면을 선택합니다.

예를 들어 Chat 화면을 개발한다면:

```text
수정 파일:
  pages/03_chat.py

실행 명령:
  streamlit run .\app.py

확인 방법:
  브라우저 왼쪽 사이드바에서 03_chat 선택
```

보통 아래처럼 page 파일을 직접 실행하지 않습니다.

```powershell
streamlit run .\pages\03_chat.py
```

직접 실행하면 해당 page만 단독 앱처럼 열리기 때문에, 전체 앱의 진입점, sidebar 로그인, 다른 화면과의 이동 흐름을 함께 확인하기 어렵습니다.

### 각 화면은 무엇을 담당하나요?

| 화면 | 담당 파일 | 개발자가 구현할 내용 |
| --- | --- | --- |
| 메뉴 구성 | `app.py` | `st.Page`, `st.navigation()`으로 화면 이름과 순서 정의 |
| 회원가입 | `pages/01_signup.py` | 가입 폼, 입력값 검증, 가입 결과 표시 |
| 로그조회 | `pages/02_log_view.py` | 로그 테이블, level 필터, 차트 |
| Chat | `pages/03_chat.py` | 메시지 입력, 대화 출력, mock assistant 응답 |
| 데이터베이스조회 | `pages/04_database_view.py` | 테이블 선택, 데이터프레임 표시 |
| 공통 기능 | `frontend_common.py` | 로그인 상태, 로그아웃, sample data, 공통 sidebar |

### 팀 개발에서는 어떻게 나누나요?

실제 팀 개발에서는 화면 단위로 담당자를 나눕니다.

예:

```text
개발자 A -> 회원가입 화면
개발자 B -> 로그조회 화면
개발자 C -> Chat 화면
개발자 D -> 데이터베이스조회 화면
공통 담당자 또는 팀 리드 -> frontend_common.py, app.py
```

이렇게 나누면 각 개발자가 자기 화면 파일을 중심으로 작업할 수 있습니다.

```text
개발자 A가 주로 수정하는 파일:
  pages/01_signup.py

개발자 B가 주로 수정하는 파일:
  pages/02_log_view.py

개발자 C가 주로 수정하는 파일:
  pages/03_chat.py

개발자 D가 주로 수정하는 파일:
  pages/04_database_view.py
```

### 팀 개발에서 중요한 규칙

#### 1. 공통 코드는 마음대로 바꾸지 않습니다.

`frontend_common.py`는 모든 page가 함께 쓰는 파일입니다.

여기에 들어가는 예:

```text
로그인 상태 초기화
로그인/로그아웃 함수
공통 sidebar
sample 로그 데이터
sample DB 데이터
```

공통 파일을 바꾸면 모든 화면에 영향을 줄 수 있습니다. 따라서 팀에서는 보통 아래처럼 정합니다.

```text
공통 파일 수정 전:
  팀원에게 먼저 공유
  어떤 page에 영향이 있는지 확인
  수정 후 모든 page를 한 번씩 실행 확인
```

#### 2. 각 page 파일은 자기 화면만 담당합니다.

`pages/03_chat.py`에서 회원가입 UI를 고치거나, `pages/01_signup.py`에서 로그조회 로직을 고치면 구조가 흐려집니다.

좋은 기준:

```text
회원가입 관련 UI -> pages/01_signup.py
로그조회 관련 UI -> pages/02_log_view.py
Chat 관련 UI -> pages/03_chat.py
DB 조회 관련 UI -> pages/04_database_view.py
여러 화면에서 반복되는 함수 -> frontend_common.py
```

#### 3. page 간 데이터 공유는 session_state로 합니다.

이 예제에서는 로그인 상태와 chat 메시지를 `st.session_state`에 저장합니다.

```text
is_logged_in
current_user
chat_messages
registered_users
```

각 page는 시작할 때 `init_state()`를 호출해 필요한 값이 없을 때 기본값을 만들어 둡니다.

```python
from frontend_common import init_state

init_state()
```

이 호출이 없으면 특정 page를 먼저 열었을 때 session_state key가 없어서 오류가 날 수 있습니다.

#### 4. 작업 순서를 정하고 개발합니다.

추천 순서:

```text
1. app.py에서 전체 앱 실행 확인
2. frontend_common.py에서 로그인 sidebar 확인
3. pages/01_signup.py 회원가입 화면 개발
4. pages/02_log_view.py 로그조회 화면 개발
5. pages/03_chat.py Chat 화면 개발
6. pages/04_database_view.py DB 조회 화면 개발
7. 모든 page를 왼쪽 사이드바에서 한 번씩 열어 최종 확인
```

#### 5. 충돌을 줄이는 방법

팀원이 동시에 같은 파일을 수정하면 Git 충돌이 생기기 쉽습니다.

충돌을 줄이는 방법:

```text
각자 담당 page 파일을 정합니다.
공통 파일(frontend_common.py)은 한 사람이 관리하거나, 수정 전에 팀에 알립니다.
작은 단위로 자주 commit합니다.
작업 전 최신 코드를 pull합니다.
PR 또는 코드 리뷰에서 다른 page에 영향이 있는지 확인합니다.
```

## Multipage와 Tabs 차이

### 06과 07의 차이

| 구분 | 06 multipage | 07 tabs |
| --- | --- | --- |
| 화면 이동 | 왼쪽 메뉴 | 상단 탭 |
| Streamlit 기능 | `st.Page`, `st.navigation()` | `st.tabs()` |
| 코드 분리 | `pages/*.py` | `tab_pages/*.py` |
| 적합한 경우 | 화면이 독립적이고 많을 때 | 한 화면 안에서 정보를 빠르게 전환할 때 |

### 개발 방법

탭 화면을 수정할 때도 항상 `app.py`를 실행합니다.

```powershell
streamlit run .\app.py
```

예를 들어 Chat 탭을 수정하고 싶다면:

```text
수정 파일:
  tab_pages/chat_tab.py

실행 명령:
  streamlit run .\app.py

확인 방법:
  브라우저 상단 탭에서 "Chat" 선택
```
