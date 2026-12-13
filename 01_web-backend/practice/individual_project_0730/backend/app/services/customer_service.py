"""Supabase의 customers 테이블을 사용하는 고객 서비스입니다."""

import base64
import hashlib
import secrets
from datetime import datetime, timezone

from app.core.supabase import get_supabase_client
from app.schemas.customer_schema import CustomerCreate, CustomerUpdate


CUSTOMER_TABLE = "customers"
PUBLIC_COLUMNS = "id,name,age,created_at"


class CustomerAlreadyExistsError(Exception):
    """동일한 아이디의 고객이 이미 존재합니다."""


class CustomerDatabaseError(Exception):
    """Supabase 처리 중 오류가 발생했습니다."""


def _hash_password(password: str) -> str:
    iterations = 600_000
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return "$".join(
        [
            "pbkdf2_sha256",
            str(iterations),
            base64.b64encode(salt).decode("ascii"),
            base64.b64encode(password_hash).decode("ascii"),
        ]
    )


def create_customer(customer: CustomerCreate):
    if get_customer(customer.id) is not None:
        raise CustomerAlreadyExistsError

    customer_data = {
        "id": customer.id,
        "pwd_hash": _hash_password(customer.pwd),
        "name": customer.name,
        "age": customer.age,
    }

    try:
        response = (
            get_supabase_client()
            .table(CUSTOMER_TABLE)
            .insert(customer_data)
            .execute()
        )
    except Exception as error:
        raise CustomerDatabaseError from error

    if not response.data:
        raise CustomerDatabaseError

    return response.data[0]


def get_customers():
    try:
        response = (
            get_supabase_client()
            .table(CUSTOMER_TABLE)
            .select(PUBLIC_COLUMNS)
            .order("created_at", desc=True)
            .execute()
        )
    except Exception as error:
        raise CustomerDatabaseError from error

    return response.data or []


def get_customer(customer_id: str):
    try:
        response = (
            get_supabase_client()
            .table(CUSTOMER_TABLE)
            .select(PUBLIC_COLUMNS)
            .eq("id", customer_id)
            .limit(1)
            .execute()
        )
    except Exception as error:
        raise CustomerDatabaseError from error

    return response.data[0] if response.data else None


def update_customer(
    customer_id: str,
    customer_update: CustomerUpdate,
):
    if get_customer(customer_id) is None:
        return None

    requested_data = customer_update.model_dump(
        exclude_unset=True,
        exclude_none=True,
    )
    update_data = {}

    if "pwd" in requested_data:
        update_data["pwd_hash"] = _hash_password(requested_data["pwd"])
    if "name" in requested_data:
        update_data["name"] = requested_data["name"]
    if "age" in requested_data:
        update_data["age"] = requested_data["age"]

    if not update_data:
        return get_customer(customer_id)

    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()

    try:
        response = (
            get_supabase_client()
            .table(CUSTOMER_TABLE)
            .update(update_data)
            .eq("id", customer_id)
            .execute()
        )
    except Exception as error:
        raise CustomerDatabaseError from error

    if not response.data:
        return None

    return response.data[0]


def delete_customer(customer_id: str):
    customer = get_customer(customer_id)

    if customer is None:
        return None

    try:
        response = (
            get_supabase_client()
            .table(CUSTOMER_TABLE)
            .delete()
            .eq("id", customer_id)
            .execute()
        )
    except Exception as error:
        raise CustomerDatabaseError from error

    if not response.data:
        return customer

    return response.data[0]


def check_database_connection() -> None:
    try:
        (
            get_supabase_client()
            .table(CUSTOMER_TABLE)
            .select("id")
            .limit(1)
            .execute()
        )
    except Exception as error:
        raise CustomerDatabaseError from error
