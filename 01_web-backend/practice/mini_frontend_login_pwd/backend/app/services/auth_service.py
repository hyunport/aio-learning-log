from fastapi import HTTPException
from psycopg.errors import UniqueViolation

from app.core.database import get_connection
from app.core.password import hash_password, verify_password
from app.schemas.auth_scheme import (
    AuthCreate,
    AuthLogin,
    AuthPasswordUpdate,
    AuthPublic,
)


def sign_up_process(auth: AuthCreate) -> AuthPublic:
    """새 고객을 로컬 PostgreSQL에 등록한다."""

    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO customers (id, pwd, name)
                    VALUES (%s, %s, %s)
                    RETURNING id, name
                    """,
                    (auth.id, hash_password(auth.pwd), auth.name),
                )
                customer = cursor.fetchone()
    except UniqueViolation as error:
        raise HTTPException(
            status_code=409,
            detail="이미 사용 중인 아이디입니다.",
        ) from error

    if customer is None:
        raise HTTPException(status_code=500, detail="고객 등록에 실패했습니다.")

    return AuthPublic.model_validate(customer)


def sign_in_process(auth: AuthLogin) -> AuthPublic:
    """아이디와 해시 비밀번호를 확인한다."""

    customer = _customer_get(auth.id)
    if customer is None or not verify_password(auth.pwd, customer["pwd"]):
        raise HTTPException(
            status_code=401,
            detail="아이디 또는 비밀번호가 올바르지 않습니다.",
        )

    return AuthPublic.model_validate(customer)


def sign_out_process(input_id: str) -> AuthPublic:
    """현재 구조에서는 Frontend 세션 제거에 사용할 고객 ID만 반환한다."""

    return AuthPublic(id=input_id)


def get_customer_process(input_id: str) -> AuthPublic:
    """고객 ID로 공개 가능한 고객 정보를 조회한다."""

    customer = _customer_get(input_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")

    return AuthPublic.model_validate(customer)


def change_password_process(auth: AuthPasswordUpdate) -> AuthPublic:
    """현재 비밀번호를 확인하고 새 해시 비밀번호를 저장한다."""

    customer = _customer_get(auth.id)
    if customer is None:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")

    if not verify_password(auth.current_pwd, customer["pwd"]):
        raise HTTPException(status_code=401, detail="현재 비밀번호가 올바르지 않습니다.")

    if verify_password(auth.new_pwd, customer["pwd"]):
        raise HTTPException(
            status_code=400,
            detail="새 비밀번호는 현재 비밀번호와 달라야 합니다.",
        )

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE customers
                SET pwd = %s
                WHERE id = %s
                RETURNING id, name
                """,
                (hash_password(auth.new_pwd), auth.id),
            )
            updated_customer = cursor.fetchone()

    if updated_customer is None:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")

    return AuthPublic.model_validate(updated_customer)


def _customer_get(customer_id: str) -> dict | None:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, pwd, name
                FROM customers
                WHERE id = %s
                """,
                (customer_id,),
            )
            return cursor.fetchone()
