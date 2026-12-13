"""초보자를 위한 가장 간단한 Streamlit 멀티페이지 앱입니다."""

import streamlit as st
from streamlit_session_browser_storage import SessionStorage


st.set_page_config(
    page_title="Layout",
    page_icon="🌱",
    layout="wide",
)

#----------리더가 여기 까지는 만들어서 배포하는게 좋음-----------------------------
home_page = st.Page("app_pages/01_home.py", title="홈", icon="🏠", default=True)
login_page = st.Page("app_pages/00_login.py", title="로그인", icon="🔐")
signup_page = st.Page("app_pages/02_signup.py", title="회원가입", icon="📝")
log_page = st.Page("app_pages/03_log_view.py", title="LOG조회", icon="📋")
database_page = st.Page("app_pages/05_database_view.py")
df_page = st.Page("app_pages/chart.py")
chart_page = st.Page("app_pages/df.py")
student_page = st.Page("app_pages/student.py")

pages = [home_page, login_page, signup_page, log_page ,database_page, df_page, chart_page, student_page]

navigation = st.navigation(pages, position="hidden")

with st.sidebar:
    st.info("화면왼쪽")
    st.divider()
    st.page_link(home_page, icon="🏠")
    st.page_link(login_page, icon="🏠")
    st.page_link(signup_page, icon="🏠")
    st.page_link(log_page, icon="🏠")
    st.page_link(database_page, icon="🏠")
    st.page_link(df_page, icon="🏠")
    st.page_link(chart_page, icon="🏠")
    st.page_link(student_page, icon="🏠")

navigation.run()
