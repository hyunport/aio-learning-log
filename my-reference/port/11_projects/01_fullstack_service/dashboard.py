"""서비스 로그 입력·최근 목록·수준별 집계를 한 화면에 표시한다."""

import os

import httpx
import pandas as pd
import streamlit as st

base_url = os.getenv("LOG_API_URL", "http://localhost:8000")
st.title("실시간 서비스 로그 Dashboard")


def sse_events():
    with httpx.stream("GET", f"{base_url}/stream/logs", timeout=None) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if line.startswith("data: ") and line != "data: {}":
                yield line.removeprefix("data: ") + "\n"

with st.form("log"):
    service = st.text_input("서비스", "backend")
    level = st.selectbox("수준", ["INFO", "WARNING", "ERROR"])
    message = st.text_input("메시지")
    submitted = st.form_submit_button("로그 전송")

if submitted:
    response = httpx.post(f"{base_url}/logs", json={"service": service, "level": level, "message": message}, timeout=10)
    if response.is_success:
        st.success("로그를 저장했습니다.")
    else:
        st.error(response.text)

if st.button("새로고침"):
    st.cache_data.clear()

if st.button("SSE 실시간 수신 시작"):
    st.write_stream(sse_events)

try:
    logs = httpx.get(f"{base_url}/logs", timeout=10).json()
    frame = pd.DataFrame(logs)
    st.dataframe(frame, use_container_width=True)
    if not frame.empty:
        st.bar_chart(frame["level"].value_counts())
except httpx.HTTPError as error:
    st.error(f"로그 조회 실패: {error}")
