"""Capa de datos unificada: Turso (producción) o SQLite local (dev)."""
import os
from datetime import datetime, timezone

TURSO_URL = os.environ.get("TURSO_DATABASE_URL")
TURSO_TOKEN = os.environ.get("TURSO_AUTH_TOKEN")

if TURSO_URL and TURSO_TOKEN:
    import libsql_experimental as libsql
    _USE_TURSO = True
else:
    import sqlite3
    _USE_TURSO = False

DB_PATH = "leo.db"


def _connect():
    if _USE_TURSO:
        conn = libsql.connect(
            "leo.db", sync_url=TURSO_URL, auth_token=TURSO_TOKEN
        )
        conn.sync()
        return conn
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = _connect()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        user_id TEXT PRIMARY KEY,
        level INTEGER DEFAULT 1,
        points INTEGER DEFAULT 0,
        streak INTEGER DEFAULT 0,
        state TEXT DEFAULT 'idle',
        current_passage_id TEXT,
        current_question_id TEXT,
        passage_start_ts INTEGER DEFAULT 0,
        passage_word_count INTEGER DEFAULT 0,
        created_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS interactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        event TEXT,
        ref_id TEXT,
        critical_score INTEGER DEFAULT 0,
        ppm_proxy REAL DEFAULT 0,
        ts TEXT
    )""")
    conn.commit()
    conn.close()


def get_user(user_id):
    conn = _connect()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    if row is None:
        user = {
            "user_id": user_id,
            "level": 1,
            "points": 0,
            "streak": 0,
            "state": "idle",
            "current_passage_id": None,
            "current_question_id": None,
            "passage_start_ts": 0,
            "passage_word_count": 0,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        update_user(user)
        return user
    return dict(row)


def update_user(user):
    conn = _connect()
    c = conn.cursor()
    c.execute("""INSERT INTO users
        (user_id, level, points, streak, state, current_passage_id,
         current_question_id, passage_start_ts, passage_word_count, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            level = excluded.level,
            points = excluded.points,
            streak = excluded.streak,
            state = excluded.state,
            current_passage_id = excluded.current_passage_id,
            current_question_id = excluded.current_question_id,
            passage_start_ts = excluded.passage_start_ts,
            passage_word_count = excluded.passage_word_count""",
        (user["user_id"], user["level"], user["points"], user["streak"],
         user["state"], user.get("current_passage_id"),
         user.get("current_question_id"), user.get("passage_start_ts", 0),
         user.get("passage_word_count", 0),
         user.get("created_at", datetime.now(timezone.utc).isoformat())))
    conn.commit()
    conn.close()


def log_interaction(user_id, event, ref_id="", critical_score=0, ppm_proxy=0.0):
    conn = _connect()
    c = conn.cursor()
    c.execute("""INSERT INTO interactions
        (user_id, event, ref_id, critical_score, ppm_proxy, ts)
        VALUES (?, ?, ?, ?, ?, ?)""",
        (user_id, event, ref_id, critical_score, ppm_proxy,
         datetime.now(timezone.utc).isoformat()))
    conn.commit()
    conn.close()
