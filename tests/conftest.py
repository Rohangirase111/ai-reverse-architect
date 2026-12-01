"""Shared test setup.

Every test gets its own temporary database, so no test writes to storage\app.db.
Users 1 to 50 exist in that temporary database, so fake user ids used by older tests can be saved.
"""

import pytest

from backend.api import auth_routes
from backend.database import get_connection, init_db


@pytest.fixture(autouse=True)
def temp_app_database(tmp_path, monkeypatch):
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