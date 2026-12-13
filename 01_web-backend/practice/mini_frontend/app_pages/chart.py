import streamlit as st
import pandas as pd  # 목록 데이터를 표와 차트로 다루기 위해 pandas를 pd라는 별칭으로 가져옵니다.

st.set_page_config(page_title="학습 진도 대시보드", layout="wide")  # 대시보드가 넓게 보이도록 페이지 레이아웃을 wide로 설정합니다.

df = pd.DataFrame(  # 학습자 목록을 DataFrame으로 만들어 표, 지표, 차트에 함께 사용합니다.
    [
        {"name": "Kim", "course": "Python", "progress": 75, "score": 80},  # 한 행은 한 명의 학습자 데이터를 의미합니다.
        {"name": "Lee", "course": "Streamlit", "progress": 90, "score": 88},  # course는 필터 조건으로 사용됩니다.
        {"name": "Park", "course": "Streamlit", "progress": 60, "score": 72},  # progress와 score는 지표와 차트에 사용됩니다.
        {"name": "Choi", "course": "FastAPI", "progress": 45, "score": 68},  # 이후 Supabase 조회 결과도 비슷한 목록 형태로 다룰 수 있습니다.
    ]
)


st.title("Chart")