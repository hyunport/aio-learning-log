from datetime import datetime

import pandas as pd
import streamlit as st

from clients.customer_client import (
    delete_customer,
    get_customers,
    update_customer,
)
from core.api_client import BackendAPIError


def format_created_at(value: str) -> str:
    """백엔드의 ISO 날짜를 읽기 쉬운 형식으로 변환합니다."""
    try:
        return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return str(value)


@st.dialog("고객 정보 수정")
def show_update_dialog(customer: dict) -> None:
    st.caption(f"아이디: {customer['id']}")

    with st.form(f"update_form_{customer['id']}"):
        password = st.text_input(
            "새 비밀번호",
            type="password",
            placeholder="수정할 비밀번호를 입력하세요",
        )
        name = st.text_input("이름", value=customer["name"])
        age = st.number_input(
            "나이",
            min_value=1,
            max_value=150,
            value=int(customer["age"]),
            step=1,
        )
        submitted = st.form_submit_button(
            "수정 저장",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        name = name.strip()

        if not password or not name:
            st.warning("새 비밀번호와 이름을 모두 입력해 주세요.")
            return

        try:
            update_customer(
                customer["id"],
                {
                    "pwd": password,
                    "name": name,
                    "age": int(age),
                },
            )
            st.session_state["customer_message"] = "고객 정보가 수정되었습니다."
            st.rerun()
        except BackendAPIError as error:
            st.error(str(error))


@st.dialog("고객 삭제")
def show_delete_dialog(customer: dict) -> None:
    st.warning(f"{customer['name']} 고객을 정말 삭제하시겠습니까?")
    st.caption("삭제한 고객 정보는 복구할 수 없습니다.")

    col_cancel, col_delete = st.columns(2)
    with col_cancel:
        if st.button("취소", use_container_width=True):
            st.rerun()
    with col_delete:
        if st.button(
            "삭제",
            type="primary",
            use_container_width=True,
            key=f"confirm_delete_{customer['id']}",
        ):
            try:
                delete_customer(customer["id"])
                st.session_state["customer_message"] = "고객이 삭제되었습니다."
                st.rerun()
            except BackendAPIError as error:
                st.error(str(error))


st.title("👥 고객 목록")
st.write("등록된 고객을 조회하고 수정하거나 삭제할 수 있습니다.")

message = st.session_state.pop("customer_message", None)
if message:
    st.success(message)

if st.button("목록 새로고침"):
    st.rerun()

try:
    with st.spinner("고객 목록을 불러오고 있습니다."):
        customers = get_customers()

    if not customers:
        st.info("등록된 고객이 없습니다.")
    else:
        st.caption(f"총 {len(customers)}명의 고객이 등록되어 있습니다.")

        table_data = [
            {
                "아이디": customer["id"],
                "이름": customer["name"],
                "나이": customer["age"],
                "생성 시간": format_created_at(customer["created_at"]),
            }
            for customer in customers
        ]
        st.dataframe(
            pd.DataFrame(table_data),
            use_container_width=True,
            hide_index=True,
        )

        st.subheader("고객 관리")
        for customer in customers:
            with st.container(border=True):
                col_info, col_update, col_delete = st.columns([5, 1, 1])
                with col_info:
                    st.markdown(f"**{customer['name']}** · {customer['id']}")
                    st.caption(f"{customer['age']}세")
                with col_update:
                    if st.button(
                        "수정",
                        key=f"update_{customer['id']}",
                        use_container_width=True,
                    ):
                        show_update_dialog(customer)
                with col_delete:
                    if st.button(
                        "삭제",
                        key=f"delete_{customer['id']}",
                        use_container_width=True,
                    ):
                        show_delete_dialog(customer)

except BackendAPIError as error:
    st.error(str(error))
