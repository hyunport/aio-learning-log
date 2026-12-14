"""MCP의 세부 구현을 모르고 Backend API만 호출하는 화면."""

import httpx
import streamlit as st

st.title("MCP 날씨")
city = st.text_input("도시", "서울")

if st.button("조회"):
    try:
        response = httpx.post("http://localhost:8000/weather", json={"city": city}, timeout=20)
        response.raise_for_status()
        st.json(response.json())
    except httpx.HTTPError as error:
        st.error(f"호출 실패: {error}")

