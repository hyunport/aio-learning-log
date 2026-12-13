"""FastAPI 고객 관리 백엔드와 연결되는 Streamlit 앱입니다."""

import streamlit as st


st.set_page_config(
    page_title="고객 관리",
    page_icon="👥",
    layout="wide",
)

st.markdown(
    """
    <style>
    section[data-testid="stSidebar"] {
        width: 220px !important;
        min-width: 220px !important;
    }
    .block-container {
        max-width: 1200px;
        padding-top: 2.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

home_page = st.Page(
    "app_pages/01_home.py",
    title="대시보드",
    icon="🏠",
    default=True,
)
create_page = st.Page(
    "app_pages/02_customer_create.py",
    title="고객 등록",
    icon="➕",
)
list_page = st.Page(
    "app_pages/03_customer_list.py",
    title="고객 목록",
    icon="👥",
)

with st.sidebar:
    st.title("고객 관리")
    st.caption("FastAPI 고객 CRUD")
    st.divider()
    st.page_link(home_page)
    st.page_link(create_page)
    st.page_link(list_page)

navigation = st.navigation(
    [home_page, create_page, list_page],
    position="hidden",
)
navigation.run()
