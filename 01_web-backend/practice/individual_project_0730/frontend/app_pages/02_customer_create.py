import streamlit as st

from clients.customer_client import create_customer
from core.api_client import BackendAPIError


st.title("➕ 고객 등록")
st.write("새로운 고객 정보를 입력해 주세요.")

with st.form("customer_create_form", clear_on_submit=True):
    customer_id = st.text_input(
        "아이디",
        placeholder="예: user03",
    )
    password = st.text_input(
        "비밀번호",
        type="password",
        placeholder="비밀번호를 입력하세요",
    )
    name = st.text_input(
        "이름",
        placeholder="예: 홍길동",
    )
    age = st.number_input(
        "나이",
        min_value=1,
        max_value=150,
        value=20,
        step=1,
    )
    submitted = st.form_submit_button(
        "고객 등록",
        type="primary",
        use_container_width=True,
    )

if submitted:
    customer_id = customer_id.strip()
    name = name.strip()

    if not customer_id or not password or not name:
        st.warning("아이디, 비밀번호, 이름을 모두 입력해 주세요.")
    else:
        payload = {
            "id": customer_id,
            "pwd": password,
            "name": name,
            "age": int(age),
        }

        try:
            with st.spinner("고객을 등록하고 있습니다."):
                created_customer = create_customer(payload)

            st.success(f"{created_customer['name']} 고객이 등록되었습니다.")
            st.json(
                {
                    "아이디": created_customer["id"],
                    "이름": created_customer["name"],
                    "나이": created_customer["age"],
                }
            )
        except BackendAPIError as error:
            st.error(str(error))
