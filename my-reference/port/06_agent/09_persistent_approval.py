"""승인 대기 Action을 SQLite에 저장해 프로세스 재시작 후에도 재개한다."""

import json
import sqlite3
import uuid
from pathlib import Path


class ApprovalStore:
    def __init__(self, path: Path) -> None:
        self.connection = sqlite3.connect(path)
        self.connection.execute("CREATE TABLE IF NOT EXISTS approvals (id TEXT PRIMARY KEY, action TEXT, arguments TEXT, status TEXT)")

    def pause(self, action: str, arguments: dict) -> str:
        approval_id = str(uuid.uuid4())
        self.connection.execute("INSERT INTO approvals VALUES (?, ?, ?, ?)", (approval_id, action, json.dumps(arguments, ensure_ascii=False), "pending"))
        self.connection.commit()
        return approval_id

    def decide(self, approval_id: str, approved: bool) -> None:
        status = "approved" if approved else "rejected"
        cursor = self.connection.execute("UPDATE approvals SET status = ? WHERE id = ?", (status, approval_id))
        if cursor.rowcount != 1:
            raise KeyError("approval not found")
        self.connection.commit()

    def resume(self, approval_id: str) -> tuple[str, dict, str]:
        row = self.connection.execute("SELECT action, arguments, status FROM approvals WHERE id = ?", (approval_id,)).fetchone()
        if row is None:
            raise KeyError("approval not found")
        return row[0], json.loads(row[1]), row[2]

