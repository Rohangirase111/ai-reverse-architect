"""Saves multi-agent runs per user and counts runs for the daily limit.

Each saved run is stored as JSON text. Every query filters by user_id,
so one user can never read another user's runs.
The daily limit comes from AGENT_DAILY_RUN_LIMIT (default 5).
"""
import time
from pathlib import Path

from backend.config import get_settings
from backend.database import DEFAULT_DB_PATH, get_connection, init_db, uses_postgres

DAILY_RUN_LIMIT = get_settings().agent_daily_run_limit
ONE_DAY_SECONDS = 24 * 60 * 60

CREATE_RUNS_TABLE_SQLITE = """
CREATE TABLE IF NOT EXISTS agent_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    app_name TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    result_json TEXT NOT NULL
)
"""

CREATE_RUNS_TABLE_POSTGRES = """
CREATE TABLE IF NOT EXISTS agent_runs (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    app_name TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at BIGINT NOT NULL,
    result_json TEXT NOT NULL
)
"""


def _open(db_path: Path):
    """Open a connection and make sure the users and agent_runs tables exist."""
    init_db(db_path)
    connection = get_connection(db_path)
    table_sql = CREATE_RUNS_TABLE_POSTGRES if uses_postgres() else CREATE_RUNS_TABLE_SQLITE
    connection.execute(table_sql)
    connection.commit()
    return connection


def count_runs_today(user_id: int, db_path: Path = DEFAULT_DB_PATH, now: int | None = None) -> int:
    """Counts this user's runs in the last 24 hours. Failed runs also count, because they used quota."""
    current = int(time.time()) if now is None else now
    connection = _open(db_path)
    try:
        row = connection.execute(
            "SELECT COUNT(*) AS total FROM agent_runs WHERE user_id = ? AND created_at >= ?",
            (user_id, current - ONE_DAY_SECONDS),
        ).fetchone()
        return int(row["total"])
    finally:
        connection.close()


def save_run(
    user_id: int,
    app_name: str,
    status: str,
    result_json: str,
    db_path: Path = DEFAULT_DB_PATH,
    now: int | None = None,
) -> int:
    """Saves one run for one user and returns the new run id."""
    current = int(time.time()) if now is None else now
    connection = _open(db_path)
    try:
        row = connection.execute(
            "INSERT INTO agent_runs (user_id, app_name, status, created_at, result_json) "
            "VALUES (?, ?, ?, ?, ?) RETURNING id",
            (user_id, app_name, status, current, result_json),
        ).fetchone()
        connection.commit()
        return int(row[0])
    finally:
        connection.close()


def list_runs(user_id: int, db_path: Path = DEFAULT_DB_PATH, limit: int = 20) -> list[dict]:
    """Returns this user's most recent runs, newest first, without the full result."""
    connection = _open(db_path)
    try:
        rows = connection.execute(
            "SELECT id, app_name, status, created_at FROM agent_runs WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def get_run_json(user_id: int, run_id: int, db_path: Path = DEFAULT_DB_PATH) -> str | None:
    """Returns the saved JSON for one run, but only if it belongs to this user. Otherwise None."""
    connection = _open(db_path)
    try:
        row = connection.execute(
            "SELECT result_json FROM agent_runs WHERE id = ? AND user_id = ?",
            (run_id, user_id),
        ).fetchone()
        return None if row is None else str(row["result_json"])
    finally:
        connection.close()