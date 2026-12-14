"""반복 조회는 캐시하고 네트워크 대기·실패 상태를 표시한다."""

import httpx
import streamlit as st


@st.cache_data(ttl=60)
def load_health(base_url: str) -> dict:
    response = httpx.get(f"{base_url}/health", timeout=5)
    response.raise_for_status()
    return response.json()


base_url = st.text_input("Backend URL", "http://localhost:8000")
if st.button("상태 확인"):
    with st.spinner("서버 응답을 기다리는 중..."):
        try:
            st.success(load_health(base_url))
        except httpx.HTTPError as error:
            st.error(f"서버 상태를 확인하지 못했습니다: {error}")

