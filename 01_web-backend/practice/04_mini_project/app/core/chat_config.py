"""프로젝트의 ``.env`` 파일에 적힌 환경 변수를 불러옵니다."""

from pathlib import Path

from dotenv import load_dotenv

# 현재 파일에서 두 단계 위로 이동하면 프로젝트의 최상위 폴더가 됩니다.
# 예: app/core/chat_config.py → 프로젝트 루트
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# .env의 API 키 등을 os.getenv()로 읽을 수 있도록 운영체제 환경에 등록합니다.
load_dotenv(PROJECT_ROOT / ".env")
