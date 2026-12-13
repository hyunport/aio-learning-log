-- 확장, 테이블 구조, 초기 데이터를 확인합니다.

SELECT extname FROM pg_extension WHERE extname = 'vector';

SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_name IN ('customers', 'products')
ORDER BY table_name;

SELECT COUNT(*) AS customer_count FROM customers;
SELECT COUNT(*) AS product_count FROM products;
SELECT * FROM products ORDER BY created_at;
