"""최근 Incident와 Agent별 처리 단계를 조회하는 운영 화면."""

import os

import httpx
import pandas as pd
import streamlit as st

backend_url = os.getenv("BACKEND_URL", "http://localhost:8000")
st.title("Auto-Healing Monitor")

try:
    response = httpx.get(f"{backend_url}/incidents", timeout=10)
    response.raise_for_status()
    incidents = response.json()
    summary = [{"id": item["id"], "service": item["service"], "status": item["status"], "created_at": item["created_at"]} for item in incidents]
    st.dataframe(pd.DataFrame(summary), use_container_width=True)
    if incidents:
        selected = st.selectbox("Incident", [item["id"] for item in incidents])
        st.json(next(item for item in incidents if item["id"] == selected)["steps"])
except httpx.HTTPError as error:
    st.error(f"운영 API 조회 실패: {error}")

