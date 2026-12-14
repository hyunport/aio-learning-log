"""사용자 화면과 분리된 운영 상태 Page."""

import streamlit as st

st.title("운영 상태")
st.metric("Backend", "ready")
st.metric("저장된 대화", len(st.session_state.setdefault("messages", [])))

