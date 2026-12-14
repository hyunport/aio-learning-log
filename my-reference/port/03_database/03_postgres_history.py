"""대화와 메시지를 하나의 트랜잭션으로 영구 저장한다."""

import os

import psycopg


def save_conversation(user_id: str, title: str, messages: list[tuple[str, str]]) -> int:
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO conversations (user_id, title) VALUES (%s, %s) RETURNING id",
                (user_id, title),
            )
            conversation_id = cursor.fetchone()[0]
            cursor.executemany(
                "INSERT INTO messages (conversation_id, role, content) VALUES (%s, %s, %s)",
                [(conversation_id, role, content) for role, content in messages],
            )
    return conversation_id

