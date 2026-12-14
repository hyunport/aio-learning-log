"""로그인 Token은 화면 변수가 아니라 Session State에 보관한다."""

import streamlit as st

if "access_token" not in st.session_state:
    st.session_state.access_token = None

if st.session_state.access_token is None:
    with st.form("login"):
        email = st.text_input("이메일")
        password = st.text_input("비밀번호", type="password")
        submitted = st.form_submit_button("로그인")
    if submitted and email and password:
        st.session_state.access_token = "example-token"
        st.rerun()
else:
    st.success("로그인 상태입니다.")
    if st.button("로그아웃"):
        st.session_state.access_token = None
        st.rerun()

