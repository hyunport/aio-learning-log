"""Render 백엔드와 연동하는 Product 입력 및 조회 페이지입니다."""

import httpx
import pandas as pd
import streamlit as st


API_BASE_URL = "https://zero2-mini-porject.onrender.com"


def show_api_error(error: httpx.HTTPStatusError) -> None:
    """백엔드가 반환한 오류 내용을 사용자에게 표시합니다."""
    try:
        detail = error.response.json().get("detail", "요청을 처리하지 못했습니다.")
    except (ValueError, AttributeError):
        detail = "요청을 처리하지 못했습니다."

    st.error(f"API 오류 ({error.response.status_code}): {detail}")


def render_product_create() -> None:
    """새 Product를 백엔드에 입력합니다."""
    st.subheader("Product 입력")

    with st.form("product_create_form", clear_on_submit=True):
        product_id = st.number_input("ID", min_value=1, step=1)
        product_name = st.text_input("NAME", placeholder="상품명을 입력하세요.")
        product_price = st.number_input("PRICE", min_value=0, step=100)
        submitted = st.form_submit_button(
            "입력",
            type="primary",
            use_container_width=True,
        )

    if not submitted:
        return

    product_name = product_name.strip()
    if not product_name:
        st.warning("상품명을 입력하세요.")
        return

    payload = {
        "id": int(product_id),
        "name": product_name,
        "price": int(product_price),
    }

    try:
        with st.spinner("Product를 입력하고 있습니다."):
            response = httpx.post(
                f"{API_BASE_URL}/product/create",
                json=payload,
                timeout=15.0,
            )
            response.raise_for_status()
            product = response.json()

        st.success("Product 입력을 완료했습니다.")
        st.json(product)
    except httpx.TimeoutException:
        st.error("API 응답 시간이 초과되었습니다.")
    except httpx.HTTPStatusError as error:
        show_api_error(error)
    except httpx.RequestError:
        st.error("백엔드 서버에 연결할 수 없습니다.")
    except (TypeError, ValueError):
        st.error("백엔드 응답을 읽을 수 없습니다.")


def render_product_select() -> None:
    """백엔드에 저장된 전체 Product를 조회합니다."""
    st.subheader("Product 조회")

    if not st.button("전체 조회", type="primary", use_container_width=True):
        return

    try:
        with st.spinner("Product를 조회하고 있습니다."):
            response = httpx.get(
                f"{API_BASE_URL}/product/getall",
                timeout=15.0,
            )
            response.raise_for_status()
            products = response.json()

        if not products:
            st.info("등록된 Product가 없습니다.")
            return

        product_df = pd.DataFrame(products)
        st.success(f"{len(product_df)}개의 Product를 조회했습니다.")
        st.dataframe(product_df, use_container_width=True, hide_index=True)
    except httpx.TimeoutException:
        st.error("API 응답 시간이 초과되었습니다.")
    except httpx.HTTPStatusError as error:
        show_api_error(error)
    except httpx.RequestError:
        st.error("백엔드 서버에 연결할 수 없습니다.")
    except (TypeError, ValueError):
        st.error("백엔드 응답을 읽을 수 없습니다.")


st.title("Product 관리")

create_tab, select_tab = st.tabs(["Product 입력", "Product 조회"])

with create_tab:
    render_product_create()

with select_tab:
    render_product_select()
