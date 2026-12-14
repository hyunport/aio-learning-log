"""Session State와 Backend 호출을 결합한 최소 대화 UI."""

import streamlit as st

from api_client import ask_backend

st.set_page_config(page_title="Port Chat", page_icon="💬")
st.title("Port Chat")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

if prompt := st.chat_input("메시지를 입력하세요"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)
    try:
        answer = ask_backend(prompt)
    except RuntimeError as error:
        answer = str(error)
    st.session_state.messages.append({"role": "assistant", "content": answer})
    with st.chat_message("assistant"):
        st.write(answer)

