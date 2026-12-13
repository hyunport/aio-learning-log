from fastapi import FastAPI, HTTPException

from app.routers.customer_router import router as customer_router
from app.schemas.customer_schema import HealthResponse
from app.services.customer_service import (
    CustomerDatabaseError,
    check_database_connection,
)


app = FastAPI(
    title="고객 관리 API",
    version="1.0.0",
)

app.include_router(customer_router)


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health_check():
    try:
        check_database_connection()
    except CustomerDatabaseError as error:
        raise HTTPException(
            status_code=503,
            detail="Supabase 연결에 실패했습니다.",
        ) from error

    return {
        "status": "ok",
        "database": "connected",
    }
