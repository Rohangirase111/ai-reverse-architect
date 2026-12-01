"""Shared test setup.

Every test gets its own temporary SQLite database, so no test writes to storage\app.db
or to the live Neon database. Users 1 to 50 exist in that temporary database,
so fake user ids used by older tests can be saved.
"""
import pytest

from backend.api import auth_routes
from backend.config import get_settings
from backend.database import get_connection, init_db, uses_postgres


@pytest.fixture(autouse=True)
def temp_app_database(tmp_path, monkeypatch):
    # Force SQLite for every test, even when .env sets DATABASE_URL for the live Neon database.
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()

    # Safety stop: if this ever fails, the test stops before it touches Neon.
    assert not uses_postgres(), "Tests must use SQLite, but DATABASE_URL is still set."

    db_path = tmp_path / "shared_test.db"
    init_db(db_path)
    connection = get_connection(db_path)
    try:
        for user_id in range(1, 51):
            connection.execute(
                "INSERT INTO users (id, email, display_name, password_hash) VALUES (?, ?, ?, ?)",
                (user_id, f"user{user_id}@test.local", f"Test user {user_id}", "not-a-real-hash"),
            )
        connection.commit()
    finally:
        connection.close()

    monkeypatch.setattr(auth_routes, "DB_PATH", db_path)
    return db_path