"""Field 제약과 response_model로 API 계약을 고정한다."""

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    price: int = Field(gt=0)


class Product(ProductCreate):
    id: int


@app.post("/products", response_model=Product, status_code=201)
def create_product(payload: ProductCreate) -> Product:
    return Product(id=1, **payload.model_dump())

