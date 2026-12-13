"""Supabase 연결을 만드는 공통 도우미 모듈입니다.

이 폴더의 CRUD 예제는 모두 같은 방식으로 Supabase에 접속합니다.
연결 코드를 각 파일에 반복해서 쓰면 예제가 길어지므로 이 파일에 모아 둡니다.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from supabase import Client, create_client


# 현재 파일에서 두 단계 위로 이동해 프로젝트 루트와 .env 경로를 구합니다.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"


def get_required_env(name: str) -> str:
    """필수 환경 변수를 읽고, 비어 있거나 예시 값이면 오류를 냅니다.

    .env.example에는 `your-...`, `https://your-...` 같은 안내용 값이 들어 있습니다.
    이런 값은 실제 Supabase 접속 정보가 아니므로, Supabase 요청을 보내기 전에 막습니다.
    """

    # 값이 없으면 빈 문자열을 사용하고, 앞뒤 공백은 제거합니다.
    value = os.getenv(name, "").strip()

    # 접속 전에 설정 오류를 알려 주면 SDK에서 발생하는 복잡한 오류보다 이해하기 쉽습니다.
    if not value:
        raise RuntimeError(f"{name} 값이 없습니다. C:\\aidev\\02_supabase-ai-backend\\.env 파일을 확인하세요.")

    # .env.example의 안내용 문자열을 실제 접속 정보로 사용하는 실수를 방지합니다.
    if value.startswith(("your-", "https://your-")):
        raise RuntimeError(f"{name} 값이 예시 값입니다. Supabase Dashboard에서 실제 값을 복사해 넣어 주세요.")

    return value


def get_supabase() -> Client:
    """Supabase client를 생성합니다.

    이 예제는 백엔드 서버 코드 관점의 실습이므로 service role key를 사용합니다.
    service role key는 강한 권한을 가진 key이므로 화면 코드나 GitHub에 노출하면 안 됩니다.
    """

    # .env에 저장된 값을 os.getenv()로 읽을 수 있게 먼저 불러옵니다.
    load_dotenv(ENV_PATH)

    # URL과 service-role 키는 연결에 반드시 필요하므로 공통 함수로 검증합니다.
    url = get_required_env("SUPABASE_URL")
    service_role_key = get_required_env("SUPABASE_SERVICE_ROLE_KEY")

    # 생성한 Client는 각 서비스 함수에서 테이블을 조회하거나 수정할 때 사용합니다.
    return create_client(url, service_role_key)
