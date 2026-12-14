"""입력값을 버튼 이벤트에서 처리하고 화면에 출력한다."""

import streamlit as st

st.title("여행 예산 계산기")
destination = st.text_input("여행지")
days = st.number_input("기간", min_value=1, value=2)
daily_budget = st.number_input("하루 예산", min_value=0, value=100_000, step=10_000)

if st.button("계산"):
    st.success(f"{destination or '여행'} 총예산: {days * daily_budget:,}원")

