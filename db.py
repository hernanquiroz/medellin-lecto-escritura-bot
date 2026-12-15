"""Capa de datos unificada: Turso HTTP (si hay credenciales reales) o SQLite local."""
import os
import sqlite3
import requests
import pandas as pd
from datetime import datetime, timezone

DB_PATH = "leo.db"


def _get_credentials():
    url, token = None, None

    # Streamlit Secrets (si está en Streamlit Cloud)
    try:
        import streamlit as st
        url = st.secrets.get("TURSO_DATABASE_URL") or url
        token = st.secrets.get("TURSO_AUTH_TOKEN") or token
    except Exception:
        pass

    # Variables de entorno (Render / local)
    url = url or os.environ.get("TURSO_DATABASE_URL")
    token = token or os.environ.get("TURSO_AUTH_TOKEN")

    # Ignorar placeholders de ejemplo
    if not url or not token:
        return None, None
    if "tu-user" in url or "tuusuario" in url or "..." in token or len(token) < 50:
        return None, None

    url = url.replace("libsql://", "https://").rstrip("/")
    if url.endswith("/v2/pipeline"):
        url = url[: -len("/v2/pipeline")]

    return url, token


TURSO_URL, TURSO_TOKEN = _get_credentials()
USE_TURSO = bool(TURSO_URL and TURSO_TOKEN)


def _turso_execute(sql, args=None):
    url = f"{TURSO_URL}/v2/pipeline"
    headers = {
        "Authorization": f"Bearer {TURSO_TOKEN}",
        "Content-Type": "application/json",
    }
    stmt = {"sql": sql}
    if args:
        stmt["args"] = []
        for a in args:
            if a is None:
                stmt["args"].append({"type": "null"})
            elif isinstance(a, (int, float)) and not isinstance(a, bool):
                stmt["args"].append({"type": "integer", "value": str(a)})
            else:
                stmt["args"].append({"type": "text", "value": str(a)})

    payload = {"requests": [{"type": "execute", "stmt": stmt}]}
    r = requests.post(url, headers=headers, json=payload, timeout=15)
    if not r.ok:
        raise RuntimeError(f"Turso HTTP {r.status_code}: {r.text}")

    data = r.json()
    result = data["results"][0]["response"]["result"]
    cols = [c["name"] for c in result.get("cols", [])]
    rows = [[cell.get("value") for cell in row] for row in result.get("rows", [])]
    return cols, rows


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    ddl_users = """CREATE TABLE IF NOT EXISTS users (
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
    )"""
    ddl_interactions = """CREATE TABLE IF NOT EXISTS interactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        event TEXT,
        ref_id TEXT,
        critical_score INTEGER DEFAULT 0,
        ppm_proxy REAL DEFAULT 0,
        ts TEXT
    )"""
    if USE_TURSO:
        _turso_execute(ddl_users)
        _turso_execute(ddl_interactions)
    else:
        conn = _connect()
        conn.execute(ddl_users)
        conn.execute(ddl_interactions)
        conn.commit()
        conn.close()


def _new_user(user_id):
    return {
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


def get_user(user_id):
    if USE_TURSO:
        cols, rows = _turso_execute(
            "SELECT * FROM users WHERE user_id = ?", [user_id]
        )
        if not rows:
            user = _new_user(user_id)
            update_user(user)
            return user
        return dict(zip(cols, rows[0]))
    conn = _connect()
    row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    if row is None:
        user = _new_user(user_id)
        update_user(user)
        return user
    return dict(row)


def update_user(user):
    sql = """INSERT INTO users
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
            passage_word_count = excluded.passage_word_count"""
    args = [
        user["user_id"], user["level"], user["points"], user["streak"],
        user["state"], user.get("current_passage_id"),
        user.get("current_question_id"), user.get("passage_start_ts", 0),
        user.get("passage_word_count", 0),
        user.get("created_at", datetime.now(timezone.utc).isoformat()),
    ]
    if USE_TURSO:
        _turso_execute(sql, args)
    else:
        conn = _connect()
        conn.execute(sql, args)
        conn.commit()
        conn.close()


def log_interaction(user_id, event, ref_id="", critical_score=0, ppm_proxy=0.0):
    sql = """INSERT INTO interactions
        (user_id, event, ref_id, critical_score, ppm_proxy, ts)
        VALUES (?, ?, ?, ?, ?, ?)"""
    args = [
        user_id, event, ref_id, critical_score, ppm_proxy,
        datetime.now(timezone.utc).isoformat(),
    ]
    if USE_TURSO:
        _turso_execute(sql, args)
    else:
        conn = _connect()
        conn.execute(sql, args)
        conn.commit()
        conn.close()


# --- Funciones de lectura para el panel ---

def fetch_metrics():
    cols_expected = ["user_id", "ppm_promedio", "critico_promedio", "sesiones"]
    sql = """
        SELECT
            user_id,
            AVG(CASE WHEN event='read_done' THEN ppm_proxy END) AS ppm_promedio,
            AVG(CASE WHEN event='answer' THEN critical_score END) AS critico_promedio,
            SUM(CASE WHEN event='answer' THEN 1 ELSE 0 END) AS sesiones
        FROM interactions
        GROUP BY user_id
    """
    if USE_TURSO:
        cols, rows = _turso_execute(sql)
    else:
        conn = _connect()
        cur = conn.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = [tuple(r) for r in cur.fetchall()]
        conn.close()

    df = pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols_expected)
    for c in ["ppm_promedio", "critico_promedio", "sesiones"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def fetch_users():
    cols_expected = ["user_id", "points", "streak", "level"]
    sql = "SELECT user_id, points, streak, level FROM users"
    if USE_TURSO:
        cols, rows = _turso_execute(sql)
    else:
        conn = _connect()
        cur = conn.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = [tuple(r) for r in cur.fetchall()]
        conn.close()

    df = pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols_expected)
    for c in ["points", "streak", "level"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0).astype(int)
    return df
