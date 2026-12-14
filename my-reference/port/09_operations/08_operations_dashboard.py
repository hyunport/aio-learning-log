"""운영 API의 요약 지표와 최근 Incident를 Streamlit으로 표시한다."""

import os

import httpx
import streamlit as st

base_url = os.getenv("OPERATIONS_API_URL", "http://localhost:8000")
st.title("운영 Dashboard")

try:
    health = httpx.get(f"{base_url}/health/ready", timeout=5).json()
    incidents = httpx.get(f"{base_url}/incidents", timeout=5).json()
    left, right = st.columns(2)
    left.metric("Ready", str(health.get("ready", False)))
    right.metric("최근 Incident", len(incidents))
    st.dataframe(incidents, use_container_width=True)
except httpx.HTTPError as error:
    st.error(f"운영 API 조회 실패: {error}")

