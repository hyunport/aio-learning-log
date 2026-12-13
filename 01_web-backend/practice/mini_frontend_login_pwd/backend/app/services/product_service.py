from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.database import get_connection
from app.schemas.product_schema import ProductCreate, ProductPublic, ProductUpdate


def product_create(product: ProductCreate) -> ProductPublic | None:
    now = datetime.now(ZoneInfo("Asia/Seoul"))
    product_id = now.strftime("%Y%m%d%H%M%S%f")

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO products (id, name, price, created_at)
                VALUES (%s, %s, %s, %s)
                RETURNING id, name, price, created_at
                """,
                (product_id, product.name, product.price, now),
            )
            created_product = cursor.fetchone()

    if created_product is None:
        return None
    return ProductPublic.model_validate(created_product)


def product_get_all() -> list[ProductPublic]:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, name, price, created_at
                FROM products
                ORDER BY created_at, id
                """
            )
            products = cursor.fetchall()

    return [ProductPublic.model_validate(product) for product in products]


def product_get(product_id: str) -> ProductPublic | None:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, name, price, created_at
                FROM products
                WHERE id = %s
                """,
                (product_id,),
            )
            product = cursor.fetchone()

    if product is None:
        return None
    return ProductPublic.model_validate(product)


def product_delete(product_id: str) -> ProductPublic | None:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM products
                WHERE id = %s
                RETURNING id, name, price, created_at
                """,
                (product_id,),
            )
            deleted_product = cursor.fetchone()

    if deleted_product is None:
        return None
    return ProductPublic.model_validate(deleted_product)


def product_update(
    product_id: str,
    product: ProductUpdate,
) -> ProductPublic | None:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE products
                SET name = %s, price = %s
                WHERE id = %s
                RETURNING id, name, price, created_at
                """,
                (product.name, product.price, product_id),
            )
            updated_product = cursor.fetchone()

    if updated_product is None:
        return None
    return ProductPublic.model_validate(updated_product)
