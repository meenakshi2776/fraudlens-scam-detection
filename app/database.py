"""SQLite storage for scan history."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id TEXT PRIMARY KEY,
    session_key TEXT NOT NULL,
    created_at REAL NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('message', 'url')),
    category TEXT NOT NULL,
    score INTEGER NOT NULL,
    uncertain INTEGER NOT NULL,
    indicators TEXT NOT NULL,
    actions TEXT NOT NULL,
    excerpt TEXT
);
CREATE INDEX IF NOT EXISTS scans_by_session ON scans (session_key, created_at);
CREATE INDEX IF NOT EXISTS scans_by_age ON scans (created_at);
"""


class Database:
    def __init__(self, path: Path) -> None:
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.executescript(SCHEMA)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self._path, timeout=5)
        connection.row_factory = sqlite3.Row
        # Overwrite deleted rows on disk, so clearing history really removes it.
        connection.execute("PRAGMA secure_delete = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()
