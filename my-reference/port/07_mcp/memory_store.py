"""MCP 전송 계층과 분리된 사용자 기억 저장 정책."""

import sqlite3
from pathlib import Path

SENSITIVE_KEYS = {"password", "token", "card_number"}


class MemoryStore:
    def __init__(self, path: Path) -> None:
        self.connection = sqlite3.connect(path)
        self.connection.execute("CREATE TABLE IF NOT EXISTS memories (user_id TEXT, key TEXT, value TEXT, PRIMARY KEY(user_id, key))")

    def save(self, user_id: str, key: str, value: str, consented: bool) -> None:
        if not consented:
            raise PermissionError("사용자 저장 동의가 필요합니다.")
        if key in SENSITIVE_KEYS:
            raise ValueError("민감정보는 기억에 저장할 수 없습니다.")
        self.connection.execute(
            "INSERT INTO memories VALUES (?, ?, ?) ON CONFLICT(user_id, key) DO UPDATE SET value=excluded.value",
            (user_id, key, value),
        )
        self.connection.commit()

    def list(self, user_id: str) -> list[dict]:
        rows = self.connection.execute("SELECT key, value FROM memories WHERE user_id = ? ORDER BY key", (user_id,)).fetchall()
        return [{"key": key, "value": value} for key, value in rows]

    def delete(self, user_id: str, key: str) -> bool:
        cursor = self.connection.execute("DELETE FROM memories WHERE user_id = ? AND key = ?", (user_id, key))
        self.connection.commit()
        return cursor.rowcount == 1

