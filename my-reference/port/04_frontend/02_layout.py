"""Sidebar·Column·Tab이 담당하는 화면 영역을 확인한다."""

import streamlit as st

with st.sidebar:
    provider = st.selectbox("모델", ["Ollama", "OpenAI", "Gemini"])

left, right = st.columns(2)
left.metric("선택한 모델", provider)
right.metric("상태", "준비")

chat_tab, log_tab = st.tabs(["대화", "실행 기록"])
chat_tab.write("사용자 기능은 여기에 배치합니다.")
log_tab.write("개발·운영 정보는 여기에 배치합니다.")

