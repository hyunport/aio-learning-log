"""Form 내부 입력을 제출 버튼을 누를 때 한 번에 처리한다."""

import streamlit as st

st.title("여행 조건")
with st.form("travel-form"):
    destination = st.text_input("여행지")
    style = st.radio("여행 방식", ["절약", "일반", "여유"], horizontal=True)
    interests = st.multiselect("관심사", ["음식", "자연", "문화", "쇼핑"])
    submitted = st.form_submit_button("저장")

if submitted:
    if not destination.strip():
        st.error("여행지를 입력하세요.")
    else:
        st.success("입력이 저장되었습니다.")
        st.json({"destination": destination, "style": style, "interests": interests})

