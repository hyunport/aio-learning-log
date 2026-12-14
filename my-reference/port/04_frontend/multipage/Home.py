"""Streamlit이 pages 폴더를 자동 탐색하는 시작 화면."""

import streamlit as st

st.set_page_config(page_title="Port Dashboard", layout="wide")
st.title("Port Dashboard")
st.write("왼쪽 Page 메뉴에서 대화와 운영 상태를 선택합니다.")
st.session_state.setdefault("messages", [])

