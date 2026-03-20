"""
SQLite connection management.

The database file is resolved in this priority order:
  1. Environment variable  FASTENER_DB_PATH
  2. ~/.local/share/fastener_selector/fastener_selector.db  (XDG user data dir)
  3. A temporary in-memory database (useful for testing: set DB_IN_MEMORY=1)

The connection is initialised once per process (module-level singleton).
On first connection, the schema is created and the tables are seeded if empty.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

_connection: sqlite3.Connection | None = None


def _db_path() -> Path | str:
    """Resolve where the database file should live."""
    if os.environ.get("DB_IN_MEMORY") == "1":
        return ":memory:"
    env_path = os.environ.get("FASTENER_DB_PATH")
    if env_path:
        return Path(env_path)
    data_dir = Path.home() / ".local" / "share" / "fastener_selector"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "fastener_selector.db"


def get_connection() -> sqlite3.Connection:
    """
    Return (and lazily initialise) the process-wide SQLite connection.

    Thread safety: SQLite connections are not thread-safe by default.
    For CLI usage this is adequate.  For concurrent use, call with
    check_same_thread=False and add a threading.Lock if needed.
    """
    global _connection  # noqa: PLW0603
    if _connection is None:
        path = _db_path()
        _connection = sqlite3.connect(path, check_same_thread=False)
        _connection.row_factory = sqlite3.Row
        _connection.execute("PRAGMA journal_mode=WAL")
        _connection.execute("PRAGMA foreign_keys=ON")
        _bootstrap(_connection)
    return _connection


def reset_connection() -> None:
    """
    Close and discard the current connection.

    Used in tests to force a fresh in-memory database between test runs.
    """
    global _connection  # noqa: PLW0603
    if _connection is not None:
        _connection.close()
        _connection = None


def _bootstrap(conn: sqlite3.Connection) -> None:
    """Create schema and seed data if the database is empty."""
    from fastener_selector.db.schema import create_schema
    from fastener_selector.db.seed import seed_all

    create_schema(conn)
    seed_all(conn)
