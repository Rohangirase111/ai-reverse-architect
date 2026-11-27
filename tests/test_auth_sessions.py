"""Session tests use a temporary database, never storage/app.db."""
import hashlib
from contextlib import closing
from pathlib import Path

import pytest

from backend.database import get_connection, init_db
from backend.services.auth_service import create_session, delete_session, session_user_id


@pytest.fixture
def account(tmp_path: Path) -> tuple[Path, int]:
    path = tmp_path / "test.db"
    init_db(path)

    with closing(get_connection(path)) as db:
        # This test account has no usable password; we're testing sessions only.
        cursor = db.execute(
            "INSERT INTO users (email, display_name, password_hash) VALUES (?, ?, ?)",
            ("session@example.test", "Session Test", "!"),
        )
        user_id = cursor.lastrowid
        assert user_id is not None
        db.commit()

    return path, user_id


def test_session_lookup_and_logout(account: tuple[Path, int]) -> None:
    path, user_id = account
    token = create_session(user_id, path)

    with closing(get_connection(path)) as db:
        row = db.execute(
            "SELECT token_hash FROM sessions WHERE user_id = ?", (user_id,)
        ).fetchone()

    assert row is not None
    assert row[0] == hashlib.sha256(token.encode("utf-8")).hexdigest()
    assert session_user_id(token, path) == user_id
    assert session_user_id("unknown-token", path) is None

    delete_session(token, path)
    assert session_user_id(token, path) is None


def test_expired_session_is_rejected(account: tuple[Path, int]) -> None:
    path, user_id = account
    token = create_session(user_id, path)

    # Set the expiry in the past rather than waiting 24 hours.
    with closing(get_connection(path)) as db:
        db.execute("UPDATE sessions SET expires_at = ? WHERE user_id = ?", (0, user_id))
        db.commit()

    assert session_user_id(token, path) is None