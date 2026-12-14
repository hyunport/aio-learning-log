"""비밀값을 출력하지 않고 환경변수와 로컬 서비스 준비 상태를 확인한다."""

import os
import socket
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

VARIABLES = ["OPENAI_API_KEY", "GEMINI_API_KEY", "OLLAMA_BASE_URL", "SUPABASE_URL", "SUPABASE_KEY", "DATABASE_URL", "REDIS_URL"]
PORTS = {"ollama": ("127.0.0.1", 11434), "postgres": ("127.0.0.1", 5432), "redis": ("127.0.0.1", 6379)}


def port_open(host: str, port: int) -> bool:
    with socket.socket() as connection:
        connection.settimeout(0.5)
        return connection.connect_ex((host, port)) == 0


if __name__ == "__main__":
    print("환경변수:", {name: bool(os.getenv(name)) for name in VARIABLES})
    print("로컬 서비스:", {name: port_open(*address) for name, address in PORTS.items()})

