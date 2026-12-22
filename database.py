import os

import psycopg
from psycopg.rows import dict_row


def database_url():
    value = os.getenv("DATABASE_URL")
    if not value:
        raise RuntimeError("DATABASE_URL is not configured")
    return value


def connect():
    return psycopg.connect(database_url(), row_factory=dict_row, connect_timeout=10)


def init_db():
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS chats (
                id BIGSERIAL PRIMARY KEY,
                owner_id VARCHAR(64) NOT NULL,
                title TEXT NOT NULL DEFAULT 'New chat',
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id BIGSERIAL PRIMARY KEY,
                chat_id BIGINT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        db.execute("CREATE INDEX IF NOT EXISTS chats_owner_id_idx ON chats(owner_id)")
        db.execute("CREATE INDEX IF NOT EXISTS messages_chat_id_idx ON messages(chat_id, id)")


def create_chat(owner_id):
    with connect() as db:
        row = db.execute(
            "INSERT INTO chats (owner_id, title) VALUES (%s, 'New chat') RETURNING id",
            (owner_id,),
        ).fetchone()
        return row["id"]


def get_chats(owner_id):
    with connect() as db:
        rows = db.execute("""
            SELECT c.id, c.title, c.created_at,
                   (SELECT content FROM messages
                    WHERE chat_id = c.id AND role = 'user'
                    ORDER BY id LIMIT 1) AS first_message
            FROM chats c
            WHERE c.owner_id = %s
            ORDER BY c.id DESC
        """, (owner_id,)).fetchall()
        return [dict(row) for row in rows]


def get_messages(chat_id, owner_id):
    with connect() as db:
        rows = db.execute("""
            SELECT m.role, m.content
            FROM messages m
            JOIN chats c ON c.id = m.chat_id
            WHERE m.chat_id = %s AND c.owner_id = %s
            ORDER BY m.id
        """, (chat_id, owner_id)).fetchall()
        return [dict(row) for row in rows]


def save_message(chat_id, owner_id, role, content):
    with connect() as db:
        exists = db.execute(
            "SELECT id FROM chats WHERE id = %s AND owner_id = %s",
            (chat_id, owner_id),
        ).fetchone()
        if not exists:
            raise ValueError("Chat not found")

        db.execute(
            "INSERT INTO messages (chat_id, role, content) VALUES (%s, %s, %s)",
            (chat_id, role, content),
        )
        if role == "user":
            count_row = db.execute(
                "SELECT COUNT(*) AS count FROM messages WHERE chat_id = %s AND role = 'user'",
                (chat_id,),
            ).fetchone()
            if count_row["count"] == 1:
                title = content[:42] + ("…" if len(content) > 42 else "")
                db.execute(
                    "UPDATE chats SET title = %s WHERE id = %s AND owner_id = %s",
                    (title, chat_id, owner_id),
                )


def delete_chat(chat_id, owner_id):
    with connect() as db:
        db.execute(
            "DELETE FROM chats WHERE id = %s AND owner_id = %s",
            (chat_id, owner_id),
        )
