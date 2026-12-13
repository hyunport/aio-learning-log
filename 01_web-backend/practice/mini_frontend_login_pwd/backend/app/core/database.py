"""로컬 PostgreSQL 연결을 제공하는 공통 모듈."""

from __future__ import annotations

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"


def get_database_url() -> str:
    """환경 변수에서 PostgreSQL 접속 문자열을 읽는다."""

    load_dotenv(ENV_PATH)
    database_url = os.getenv("DATABASE_URL", "").strip()

    if not database_url:
        raise RuntimeError(
            "DATABASE_URL 값이 없습니다. backend/.env 파일을 확인하세요."
        )

    return database_url


def get_connection() -> psycopg.Connection:
    """dict 형태의 조회 결과를 반환하는 DB 연결을 생성한다.

    반환된 연결은 반드시 ``with get_connection() as connection`` 형태로
    사용한다. 정상 종료 시 commit하고 예외 발생 시 rollback한다.
    """

    return psycopg.connect(get_database_url(), row_factory=dict_row)
