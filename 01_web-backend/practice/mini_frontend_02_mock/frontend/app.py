"""초보자를 위한 가장 간단한 Streamlit 멀티페이지 앱입니다."""

import streamlit as st
from streamlit_session_browser_storage import SessionStorage

from core.auth import init_state, is_logged_in, logout


st.set_page_config(
    page_title="Layout",
    page_icon="🌱",
    layout="wide",
)

# 왼쪽 사이드바 너비 설정
st.markdown(
    """
    <style>
    section[data-testid="stSidebar"] {
        width: 200px !important;
        min-width: 200px !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# 3. 브라우저 세션 저장소 설정
storage = SessionStorage(key="login_session_storage")
stored_loginout = storage.getItem("loginout") or "logout"

if "loginout" not in st.session_state:
    init_state(stored_loginout)

if st.session_state.loginout != stored_loginout:
    storage.setItem(
        "loginout",
        st.session_state.loginout,
        key=f"save_{st.session_state.loginout}",
    )

# 4. 페이지 등록
home_page = st.Page("app_pages/01_home.py", title="홈", icon="🏠", default=True)
login_page = st.Page("app_pages/00_login.py", title="로그인", icon="🔐")
signup_page = st.Page("app_pages/02_signup.py", title="회원가입", icon="📝")
weather_page = st.Page("app_pages/03_weather.py", title="날씨조회", icon="📝")
health_page = st.Page("app_pages/04_health.py", title="서버체크", icon="📝")

product_select_page = st.Page("app_pages/product_sealect.py", title="Product 조회", icon="📝")
product_create_page = st.Page("app_pages/product_create.py", title="Product 입력", icon="📝")


# 5. 로그인 상태에 따라 접근 가능한 페이지 설정
if st.session_state.loginout == "login":
    pages = [
        home_page,
        weather_page,
        product_select_page,
        product_create_page
    ]
else:
    pages = [home_page, login_page, signup_page, health_page]

# 6. Streamlit 기본 내비게이션은 숨김
navigation = st.navigation(pages, position="hidden")

# 7. 왼쪽 사이드바 메뉴 생성
with st.sidebar:
    st.page_link(home_page)

    if st.session_state.loginout == "login":
        st.button("LOGOUT", on_click=logout, use_container_width=True)
        st.page_link(weather_page)
        st.page_link(product_select_page)
        st.page_link(product_create_page)

    else:
        st.page_link(login_page)
        st.page_link(signup_page)
        st.page_link(health_page)

# 8. 선택된 페이지 실행
navigation.run()