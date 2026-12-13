import streamlit as st

from clients.auth_client import change_password
from core.api_client import BackendAPIError
from core.auth import is_logged_in


st.title("비밀번호 변경")

if not is_logged_in():
    st.warning("로그인 후 이용할 수 있습니다.")
    st.stop()

st.info(f"{st.session_state.login_id} 사용자의 비밀번호를 변경합니다.")

with st.form("change_password_form", clear_on_submit=True):
    current_pwd = st.text_input(
        "현재 비밀번호",
        type="password",
    )

    new_pwd = st.text_input(
        "새 비밀번호",
        type="password",
    )

    new_pwd_confirm = st.text_input(
        "새 비밀번호 확인",
        type="password",
    )

    submitted = st.form_submit_button(
        "비밀번호 변경",
        use_container_width=True,
    )

if submitted:
    if not current_pwd or not new_pwd or not new_pwd_confirm:
        st.warning("모든 항목을 입력하세요.")

    elif new_pwd != new_pwd_confirm:
        st.warning("새 비밀번호와 확인 비밀번호가 일치하지 않습니다.")

    elif current_pwd == new_pwd:
        st.warning("새 비밀번호는 현재 비밀번호와 달라야 합니다.")

    elif len(new_pwd) < 4:
        st.warning("새 비밀번호는 4글자 이상이어야 합니다.")

    else:
        try:
            result = change_password(
                st.session_state.login_id,
                current_pwd,
                new_pwd,
            )

            st.success(
                f"{result['id']} 사용자의 비밀번호가 변경되었습니다."
            )

        except BackendAPIError as error:
            st.error(str(error))