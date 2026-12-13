"""고객 CRUD API 호출을 담당합니다."""

from typing import Any
from urllib.parse import quote

from core.api_client import request


def create_customer(customer: dict[str, Any]) -> dict[str, Any]:
    return request("POST", "/customers/", json=customer)


def get_customers() -> list[dict[str, Any]]:
    return request("GET", "/customers/")


def get_customer(customer_id: str) -> dict[str, Any]:
    safe_id = quote(customer_id, safe="")
    return request("GET", f"/customers/{safe_id}")


def update_customer(
    customer_id: str,
    customer: dict[str, Any],
) -> dict[str, Any]:
    safe_id = quote(customer_id, safe="")
    return request("PUT", f"/customers/{safe_id}", json=customer)


def delete_customer(customer_id: str) -> dict[str, Any]:
    safe_id = quote(customer_id, safe="")
    return request("DELETE", f"/customers/{safe_id}")
