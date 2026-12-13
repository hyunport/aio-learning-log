-- pgvector 이미지에 포함된 vector 확장을 현재 데이터베이스에서 활성화합니다.
-- 현재 범위에서는 벡터 컬럼을 만들지 않지만 이후 확장할 수 있도록 준비합니다.

CREATE EXTENSION IF NOT EXISTS vector;
