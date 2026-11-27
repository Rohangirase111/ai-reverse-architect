"""SQLite database setup.

Other files get a connection from get_connection() and call init_db() once at startup.
"""
import sqlite3
from pathlib import Path

from backend.config import PROJECT_ROOT

# The database file sits in storage/ beside the uploads. Git ignores *.db.
DEFAULT_DB_PATH = PROJECT_ROOT / "storage" / "app.db"


def get_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a connection to the database file, creating the folder if needed."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row  # lets code read columns by name
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Create the users and sessions tables if they do not exist. Safe to run many times."""
    connection = get_connection(db_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT NOT NULL PRIMARY KEY CHECK (length(token_hash) = 64),
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            )
            """
        )
        connection.commit()
    finally:
        connection.close()