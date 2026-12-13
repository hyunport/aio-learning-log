# 05_my_info.py
import streamlit as st

from clients.auth_client import get_my_info
from core.api_client import BackendAPIError
from core.auth import is_logged_in


st.title("나의 정보 조회")

if not is_logged_in():
    st.warning("로그인 후 이용할 수 있습니다.")
    st.stop()

login_id = st.session_state.login_id

st.write("조회할 ID:", login_id)

if st.button("나의 정보 조회", use_container_width=True):
    try:
        result = get_my_info(login_id)

        st.success("사용자 정보를 조회했습니다.")
        st.write("ID:", result["id"])
        st.write("이름:", result["name"])

    except BackendAPIError as error:
        st.error(str(error))

# if st.button("나의 정보 조회", use_container_width=True):
#     try:
#         result = get_my_info(login_id)

#         col_id, col_name = st.columns(2)

#         with col_id:
#             st.metric("아이디", result["id"])

#         with col_name:
#             st.metric("이름", result["name"])

#     except BackendAPIError as error:
#         st.error(str(error))