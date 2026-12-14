"""Home에서 만든 Session State를 공유하는 대화 Page."""

import streamlit as st

st.title("대화")
for message in st.session_state.setdefault("messages", []):
    st.chat_message(message["role"]).write(message["content"])

if prompt := st.chat_input("메시지"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.rerun()

