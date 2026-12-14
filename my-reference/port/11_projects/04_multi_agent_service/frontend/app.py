"""장애 이벤트를 입력하고 Auto-Healing 단계별 결과를 확인한다."""

import os

import httpx
import streamlit as st

backend_url = os.getenv("BACKEND_URL", "http://localhost:8000")
st.title("Auto-Healing 실행")

with st.form("incident"):
    service = st.text_input("서비스", "backend")
    symptom = st.text_input("증상", "응답이 없습니다")
    error_type = st.selectbox("장애 유형", ["timeout", "connection", "provider", "crash", "persistent", "unknown"])
    allow_execution = st.checkbox("Restart 등 승인 필요 작업 실행 허용")
    submitted = st.form_submit_button("장애 처리")

if submitted:
    try:
        response = httpx.post(
            f"{backend_url}/incidents",
            json={"service": service, "symptom": symptom, "error_type": error_type, "allow_execution": allow_execution},
            timeout=30,
        )
        response.raise_for_status()
        st.json(response.json())
    except httpx.HTTPError as error:
        st.error(f"Backend 호출 실패: {error}")

