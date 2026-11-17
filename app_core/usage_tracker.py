"""Persist Groq-reported prompt and completion token usage locally."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

from app_core.settings import USAGE_DB_PATH


@contextmanager
def _connect():
    Path(USAGE_DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(USAGE_DB_PATH, timeout=30)
    try:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE IF NOT EXISTS usage_calls (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        mode TEXT NOT NULL,
        call_type TEXT NOT NULL,
        model TEXT NOT NULL,
        prompt_tokens INTEGER NOT NULL,
        completion_tokens INTEGER NOT NULL,
        total_tokens INTEGER NOT NULL
    )""")
        db.execute("CREATE INDEX IF NOT EXISTS idx_usage_created_at ON usage_calls(created_at)")
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def record_usage(mode: str, call_type: str, model: str, usage: Optional[Dict]) -> Optional[Dict]:
    if not usage:
        return None
    try:
        prompt = int(usage.get("prompt_tokens") or 0)
        completion = int(usage.get("completion_tokens") or 0)
        total = int(usage.get("total_tokens") or (prompt + completion))
    except (TypeError, ValueError):
        return None
    if prompt < 0 or completion < 0 or total < 0:
        return None
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        with _connect() as db:
            cursor = db.execute("""INSERT INTO usage_calls
            (created_at, mode, call_type, model, prompt_tokens, completion_tokens, total_tokens)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (created_at, mode, call_type, model, prompt, completion, total))
            row_id = cursor.lastrowid
    except sqlite3.Error:
        # Usage logging should never interrupt an answer if the local DB is unavailable.
        return None
    return {"id": row_id, "created_at": created_at, "mode": mode, "call_type": call_type,
            "model": model, "prompt_tokens": prompt, "completion_tokens": completion,
            "total_tokens": total}


def usage_summary() -> Dict:
    today = datetime.now(timezone.utc).date().isoformat()
    with _connect() as db:
        all_time = db.execute("""SELECT COUNT(*) AS requests, COALESCE(SUM(prompt_tokens),0) AS prompt_tokens,
            COALESCE(SUM(completion_tokens),0) AS completion_tokens, COALESCE(SUM(total_tokens),0) AS total_tokens
            FROM usage_calls""").fetchone()
        today_row = db.execute("""SELECT COUNT(*) AS requests, COALESCE(SUM(prompt_tokens),0) AS prompt_tokens,
            COALESCE(SUM(completion_tokens),0) AS completion_tokens, COALESCE(SUM(total_tokens),0) AS total_tokens
            FROM usage_calls WHERE substr(created_at, 1, 10) = ?""", (today,)).fetchone()
        modes = db.execute("""SELECT mode, COUNT(*) AS requests, COALESCE(SUM(total_tokens),0) AS total_tokens
            FROM usage_calls GROUP BY mode ORDER BY total_tokens DESC""").fetchall()
        recent = db.execute("""SELECT created_at, mode, call_type, model, prompt_tokens,
            completion_tokens, total_tokens FROM usage_calls ORDER BY id DESC LIMIT 12""").fetchall()
    return {"all_time": dict(all_time), "today": dict(today_row),
            "by_mode": [dict(row) for row in modes], "recent": [dict(row) for row in recent]}
