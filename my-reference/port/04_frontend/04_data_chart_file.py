"""업로드한 CSV를 표로 확인하고 숫자 열을 차트로 표시한다."""

import pandas as pd
import streamlit as st

st.title("CSV 데이터 확인")
uploaded = st.file_uploader("CSV 파일", type=["csv"])

if uploaded is not None:
    try:
        frame = pd.read_csv(uploaded)
        st.dataframe(frame, use_container_width=True)
        numeric_columns = frame.select_dtypes("number").columns.tolist()
        if numeric_columns:
            selected = st.selectbox("차트 열", numeric_columns)
            st.line_chart(frame[selected])
        else:
            st.info("차트로 표시할 숫자 열이 없습니다.")
    except Exception as error:
        st.error(f"CSV를 읽지 못했습니다: {error}")

