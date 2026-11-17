"""Persistent SQLite FTS5 index; SQLite's bm25() supplies lexical ranking."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, List

from app_core.settings import LEXICAL_DB_PATH


@contextmanager
def _connect():
    Path(LEXICAL_DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(LEXICAL_DB_PATH, timeout=30)
    db.row_factory = sqlite3.Row
    db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING fts5(chunk_id UNINDEXED, text, source UNINDEXED, page UNINDEXED, tokenize='unicode61 remove_diacritics 2')")
    try:
        yield db
    finally:
        db.close()


def replace_source(source: str, records: List[Dict]) -> None:
    with _connect() as db:
        db.execute("DELETE FROM chunks WHERE source = ?", (source,))
        db.executemany("INSERT INTO chunks(chunk_id, text, source, page) VALUES (?, ?, ?, ?)",
                       [(row["id"], row["text"], source, row["page"]) for row in records])


def delete_source(source: str) -> int:
    with _connect() as db:
        cur = db.execute("DELETE FROM chunks WHERE source = ?", (source,))
        return cur.rowcount


def search_bm25(query: str, limit: int) -> List[Dict]:
    # FTS query syntax is not exposed to users: quote individual terms to avoid
    # malformed expressions while still matching across terms with OR semantics.
    import re
    terms = re.findall(r"[\w]+", query, flags=re.UNICODE)
    if not terms:
        return []
    expression = " OR ".join('"' + term.replace('"', '""') + '"' for term in terms)
    with _connect() as db:
        rows = db.execute("SELECT chunk_id, text, source, page, bm25(chunks, 0, 1, 0, 0) AS rank FROM chunks WHERE chunks MATCH ? ORDER BY rank LIMIT ?", (expression, limit)).fetchall()
    return [dict(row) for row in rows]


def list_sources() -> List[Dict]:
    with _connect() as db:
        rows = db.execute("SELECT source, COUNT(*) AS chunks FROM chunks GROUP BY source ORDER BY source COLLATE NOCASE").fetchall()
    return [dict(row) for row in rows]
