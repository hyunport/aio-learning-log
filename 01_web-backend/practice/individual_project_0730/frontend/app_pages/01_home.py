import streamlit as st

from clients.customer_client import get_customers
from core.api_client import BackendAPIError


st.title("🏠 고객 관리 대시보드")
st.write("FastAPI 백엔드에 등록된 고객 현황입니다.")

try:
    customers = get_customers()

    total_customers = len(customers)
    average_age = (
        sum(customer["age"] for customer in customers) / total_customers
        if total_customers
        else 0
    )

    col_total, col_average, col_status = st.columns(3)
    col_total.metric("전체 고객", f"{total_customers}명")
    col_average.metric("평균 나이", f"{average_age:.1f}세")
    col_status.metric("백엔드 상태", "연결됨")

    st.divider()
    st.subheader("빠른 시작")
    st.write("왼쪽 메뉴에서 고객을 등록하거나 전체 고객 목록을 관리할 수 있습니다.")

except BackendAPIError as error:
    st.error(str(error))
    st.info("백엔드 서버가 실행 중인지 확인해 주세요.")
