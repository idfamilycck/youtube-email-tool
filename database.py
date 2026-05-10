import sqlite3
from datetime import datetime

DB_PATH = "youtube_emails.db"


def get_conn():
    return sqlite3.connect(DB_PATH)


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS channels (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id  TEXT UNIQUE NOT NULL,
                name        TEXT,
                subscribers INTEGER,
                email       TEXT,
                status      TEXT DEFAULT 'pending',
                created_at  TEXT DEFAULT (datetime('now','localtime'))
            )
        """)
        conn.commit()


def save_channel(channel_id, name, subscribers, email):
    with get_conn() as conn:
        try:
            conn.execute(
                "INSERT INTO channels (channel_id, name, subscribers, email) VALUES (?, ?, ?, ?)",
                (channel_id, name, subscribers, email),
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False  # 이미 존재하는 채널


def get_pending_channels():
    with get_conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM channels WHERE status = 'pending' AND email IS NOT NULL"
        ).fetchall()
        return [dict(r) for r in rows]


def update_status(channel_id, status):
    with get_conn() as conn:
        conn.execute(
            "UPDATE channels SET status = ? WHERE channel_id = ?",
            (status, channel_id),
        )
        conn.commit()


def get_all_channels():
    with get_conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM channels ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def get_stats():
    with get_conn() as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END) as pending,
                SUM(CASE WHEN status='sent'    THEN 1 ELSE 0 END) as sent,
                SUM(CASE WHEN status='failed'  THEN 1 ELSE 0 END) as failed
            FROM channels
        """).fetchone()
        return dict(row)
