"""SQLite audit log stored in the user's local application data."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone


def database_path() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "CLEANSLATE"
    base.mkdir(parents=True, exist_ok=True)
    return base / "history.sqlite3"


def record_cleanup(deleted: int, reclaimed_bytes: int, skipped: int, dry_run: bool) -> None:
    with sqlite3.connect(database_path()) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS cleanup_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                deleted INTEGER NOT NULL,
                reclaimed_bytes INTEGER NOT NULL,
                skipped INTEGER NOT NULL,
                dry_run INTEGER NOT NULL
            )
        """)
        connection.execute(
            "INSERT INTO cleanup_runs(created_at, deleted, reclaimed_bytes, skipped, dry_run) VALUES (?, ?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), deleted, reclaimed_bytes, skipped, int(dry_run)),
        )
        connection.commit()


def recent_runs(limit: int = 8):
    path = database_path()
    if not path.exists():
        return []
    with sqlite3.connect(path) as connection:
        try:
            return connection.execute(
                "SELECT created_at, deleted, reclaimed_bytes, skipped, dry_run "
                "FROM cleanup_runs ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        except sqlite3.OperationalError:
            return []
