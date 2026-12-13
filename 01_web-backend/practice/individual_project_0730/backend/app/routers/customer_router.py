from fastapi import APIRouter, HTTPException

from app.schemas.customer_schema import (
    CustomerCreate,
    CustomerResponse,
    CustomerUpdate,
)
from app.services import customer_service


router = APIRouter(
    prefix="/customers",
    tags=["customers"],
)


def database_error() -> HTTPException:
    return HTTPException(
        status_code=503,
        detail="데이터베이스 처리 중 오류가 발생했습니다.",
    )


@router.post("/", response_model=CustomerResponse, status_code=201)
def create_customer(customer: CustomerCreate):
    try:
        return customer_service.create_customer(customer)
    except customer_service.CustomerAlreadyExistsError as error:
        raise HTTPException(
            status_code=409,
            detail="이미 등록된 고객 아이디입니다.",
        ) from error
    except customer_service.CustomerDatabaseError as error:
        raise database_error() from error


@router.get("/", response_model=list[CustomerResponse])
def get_customers():
    try:
        return customer_service.get_customers()
    except customer_service.CustomerDatabaseError as error:
        raise database_error() from error


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(customer_id: str):
    try:
        customer = customer_service.get_customer(customer_id)
    except customer_service.CustomerDatabaseError as error:
        raise database_error() from error

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="고객을 찾을 수 없습니다.",
        )

    return customer


@router.put("/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: str,
    customer_update: CustomerUpdate,
):
    try:
        customer = customer_service.update_customer(
            customer_id,
            customer_update,
        )
    except customer_service.CustomerDatabaseError as error:
        raise database_error() from error

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="고객을 찾을 수 없습니다.",
        )

    return customer


@router.delete("/{customer_id}", response_model=CustomerResponse)
def delete_customer(customer_id: str):
    try:
        customer = customer_service.delete_customer(customer_id)
    except customer_service.CustomerDatabaseError as error:
        raise database_error() from error

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="고객을 찾을 수 없습니다.",
        )

    return customer
