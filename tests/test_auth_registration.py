"""Registration and login tests use a temporary database, never storage/app.db."""
import sqlite3
from pathlib import Path

import pytest

from backend.services.auth_service import authenticate_user, register_user


def test_register_then_login_with_correct_password(tmp_path: Path) -> None:
    db = tmp_path / "test.db"
    user_id = register_user("Student@Example.com", "Test Student", "longpass123", db)
    assert authenticate_user("student@example.com", "longpass123", db) == user_id


def test_wrong_password_returns_none(tmp_path: Path) -> None:
    db = tmp_path / "test.db"
    register_user("student@example.com", "Test Student", "longpass123", db)
    assert authenticate_user("student@example.com", "bad-password", db) is None


def test_unknown_email_returns_none(tmp_path: Path) -> None:
    db = tmp_path / "test.db"
    assert authenticate_user("nobody@example.com", "longpass123", db) is None


def test_duplicate_email_is_rejected(tmp_path: Path) -> None:
    db = tmp_path / "test.db"
    register_user("student@example.com", "Test Student", "longpass123", db)
    with pytest.raises(ValueError, match="already exists"):
        register_user("STUDENT@example.com", "Other Name", "otherpass123", db)


def test_short_password_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="at least 8"):
        register_user("student@example.com", "Test Student", "short", tmp_path / "test.db")


def test_password_is_not_stored_in_plain_text(tmp_path: Path) -> None:
    db = tmp_path / "test.db"
    register_user("student@example.com", "Test Student", "longpass123", db)
    connection = sqlite3.connect(db)
    try:
        stored = connection.execute("SELECT password_hash FROM users").fetchone()[0]
    finally:
        connection.close()
    assert "longpass123" not in stored
    assert stored.startswith("pbkdf2_sha256$")