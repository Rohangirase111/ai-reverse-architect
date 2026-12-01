"""Database setup. Two backends, chosen by the DATABASE_URL environment variable.

- DATABASE_URL empty (local development and tests): SQLite file storage/app.db. No setup needed.
- DATABASE_URL set (deployed on Render): PostgreSQL on Neon. Its data survives restarts and
  redeploys. Render's free disk does not.

Locally, backend/config.py loads the .env file into the environment, so this reads it too.
Tests change the environment variable to "", which forces SQLite.

Other files call get_connection() and init_db(). They write queries with ? placeholders.
On PostgreSQL the wrapper below changes ? to %s, so the same query text works on both.
"""
import os
import sqlite3
from pathlib import Path

# Importing config loads the .env file into the environment before we read DATABASE_URL.
from backend.config import PROJECT_ROOT

# The SQLite file sits in storage/ beside the uploads. Git ignores *.db.
DEFAULT_DB_PATH = PROJECT_ROOT / "storage" / "app.db"


def database_url() -> str:
    """The PostgreSQL connection string, read straight from the environment. Empty means SQLite."""
    return os.environ.get("DATABASE_URL", "").strip()


def uses_postgres() -> bool:
    """True when DATABASE_URL is set, so the app uses PostgreSQL instead of SQLite."""
    return bool(database_url())


class Row(dict):
    """One result row. Read it by column name (row["email"]) or by position (row[0]), like sqlite3.Row."""

    def __init__(self, data: dict):
        super().__init__(data)
        self._values = tuple(data.values())

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        return super().__getitem__(key)


class _PostgresCursor:
    """Returns rows as Row objects, so the calling code is the same for both databases."""

    def __init__(self, cursor):
        self._cursor = cursor

    def fetchone(self):
        row = self._cursor.fetchone()
        return None if row is None else Row(row)

    def fetchall(self):
        return [Row(row) for row in self._cursor.fetchall()]


class PostgresConnection:
    """Wraps a psycopg connection with the same execute, commit and close calls used with SQLite."""

    def __init__(self, raw_connection, row_factory):
        self._raw = raw_connection
        self._row_factory = row_factory

    def execute(self, sql: str, params: tuple = ()) -> _PostgresCursor:
        cursor = self._raw.cursor(row_factory=self._row_factory)
        # Our SQL uses SQLite-style ? placeholders. PostgreSQL uses %s.
        cursor.execute(sql.replace("?", "%s"), params)
        return _PostgresCursor(cursor)

    def commit(self) -> None:
        self._raw.commit()

    def close(self) -> None:
        self._raw.close()


def is_unique_violation(exc: Exception) -> bool:
    """True when an insert broke a UNIQUE rule, for example when the email already exists."""
    if isinstance(exc, sqlite3.IntegrityError):
        return True
    # psycopg's UniqueViolation (PostgreSQL). Matched by name, so SQLite-only runs never import psycopg.
    return type(exc).__name__ == "UniqueViolation"


def _connect_postgres(url: str) -> PostgresConnection:
    """Open a PostgreSQL connection. psycopg is imported here, so SQLite-only runs do not need it."""
    import psycopg
    from psycopg.rows import dict_row

    return PostgresConnection(psycopg.connect(url), dict_row)


def get_connection(db_path: Path = DEFAULT_DB_PATH):
    """Open a connection. PostgreSQL when DATABASE_URL is set, otherwise the SQLite file."""
    if uses_postgres():
        return _connect_postgres(database_url())
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row  # lets code read columns by name
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


SQLITE_TABLES = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT NOT NULL UNIQUE,
        display_name TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sessions (
        token_hash TEXT NOT NULL PRIMARY KEY CHECK (length(token_hash) = 64),
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        expires_at INTEGER NOT NULL
    )
    """,
]

POSTGRES_TABLES = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id BIGSERIAL PRIMARY KEY,
        email TEXT NOT NULL UNIQUE,
        display_name TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sessions (
        token_hash TEXT NOT NULL PRIMARY KEY CHECK (length(token_hash) = 64),
        user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        expires_at BIGINT NOT NULL
    )
    """,
]


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Create the users and sessions tables if they do not exist. Safe to run many times."""
    connection = get_connection(db_path)
    try:
        statements = POSTGRES_TABLES if uses_postgres() else SQLITE_TABLES
        for statement in statements:
            connection.execute(statement)
        connection.commit()
    finally:
        connection.close()