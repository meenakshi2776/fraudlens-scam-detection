"""Session-scoped scan history.

Rows belong to a random browser session and disappear after a fixed number of
hours. The checked text is only stored when the user asks for it, and then only as
a short, masked excerpt.
"""

import hashlib
import json
import re
import time
import uuid

from app.database import Database
from app.services.results import Analysis

EXCERPT_CHARS = 120
MAX_ROWS = 200


def mask_sensitive(text: str) -> str:
    """Hide links' paths, email addresses and digits before anything is stored."""
    text = re.sub(r"(https?://[^\s/?#]+)[^\s]*", r"\1/…", text, flags=re.IGNORECASE)
    text = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*", "[email or UPI ID]", text)
    return re.sub(r"\d", "•", text)


def make_excerpt(kind: str, text: str, details: dict) -> str:
    if kind == "url":
        return details["host"]
    text = " ".join(mask_sensitive(text).split())
    return text if len(text) <= EXCERPT_CHARS else text[: EXCERPT_CHARS - 1] + "…"


def session_key(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class History:
    def __init__(self, database: Database, keep_hours: float) -> None:
        self._database = database
        self._keep_seconds = keep_hours * 3600

    def purge_expired(self) -> None:
        with self._database.connect() as connection:
            connection.execute(
                "DELETE FROM scans WHERE created_at < ?", (time.time() - self._keep_seconds,)
            )

    def add(self, token: str, analysis: Analysis, excerpt: str | None) -> str:
        self.purge_expired()
        scan_id = uuid.uuid4().hex
        with self._database.connect() as connection:
            connection.execute(
                "INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    scan_id,
                    session_key(token),
                    time.time(),
                    analysis.kind,
                    analysis.category,
                    analysis.score,
                    analysis.uncertain,
                    json.dumps([i.title for i in analysis.indicators]),
                    json.dumps(analysis.actions),
                    excerpt,
                ),
            )
        return scan_id

    def search(
        self, token: str, query: str = "", category: str | None = None, kind: str | None = None
    ) -> list[dict]:
        self.purge_expired()
        sql = "SELECT * FROM scans WHERE session_key = ?"
        values: list = [session_key(token)]
        if category:
            sql += " AND category = ?"
            values.append(category)
        if kind:
            sql += " AND kind = ?"
            values.append(kind)
        with self._database.connect() as connection:
            rows = connection.execute(
                f"{sql} ORDER BY created_at DESC LIMIT {MAX_ROWS}", values
            ).fetchall()
        scans = [self._to_dict(row) for row in rows]
        needle = query.strip().lower()
        return [s for s in scans if needle in self._searchable(s)] if needle else scans

    def delete(self, token: str, scan_id: str) -> bool:
        with self._database.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM scans WHERE id = ? AND session_key = ?", (scan_id, session_key(token))
            )
        return cursor.rowcount == 1

    def clear(self, token: str) -> int:
        with self._database.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM scans WHERE session_key = ?", (session_key(token),)
            )
        return cursor.rowcount

    @staticmethod
    def _searchable(scan: dict) -> str:
        parts = [scan["category"], scan["excerpt"] or "", *scan["indicators"], *scan["actions"]]
        return " ".join(parts).lower()

    @staticmethod
    def _to_dict(row) -> dict:
        return {
            "id": row["id"],
            "created_at": row["created_at"],
            "kind": row["kind"],
            "category": row["category"],
            "score": row["score"],
            "uncertain": bool(row["uncertain"]),
            "indicators": json.loads(row["indicators"]),
            "actions": json.loads(row["actions"]),
            "excerpt": row["excerpt"],
        }
