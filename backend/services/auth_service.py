"""Register users, check passwords, and create, look up, and revoke login sessions.

Works with SQLite locally and PostgreSQL on Render (see backend/database.py).
"""
import hashlib
import secrets
import time
from contextlib import closing
from pathlib import Path

from backend.database import DEFAULT_DB_PATH, get_connection, init_db, is_unique_violation
from backend.security import hash_password, verify_password

SESSION_TTL_SECONDS = 24 * 60 * 60


def _token_hash(token: str) -> str:
    """Store only a SHA-256 hash of a session token, never the token itself."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def register_user(
    email: str,
    display_name: str,
    password: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    """Create an account with a hashed password and return its user ID."""
    clean_email = email.strip().lower()
    clean_name = display_name.strip()
    if "@" not in clean_email or len(clean_email) < 5:
        raise ValueError("Please provide a valid email address.")
    if len(clean_name) < 2:
        raise ValueError("Display name must be at least 2 characters.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")

    password_hash = hash_password(password)
    init_db(db_path)
    with closing(get_connection(db_path)) as db:
        try:
            row = db.execute(
                "INSERT INTO users (email, display_name, password_hash) VALUES (?, ?, ?) RETURNING id",
                (clean_email, clean_name, password_hash),
            ).fetchone()
            db.commit()
        except Exception as exc:
            if is_unique_violation(exc):
                raise ValueError("An account with this email already exists.") from exc
            raise
    return int(row[0])


def authenticate_user(
    email: str,
    password: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> int | None:
    """Return the user ID if the email and password match, otherwise None."""
    init_db(db_path)
    with closing(get_connection(db_path)) as db:
        row = db.execute(
            "SELECT id, password_hash FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()
    if row is None or not verify_password(password, row[1]):
        return None
    return int(row[0])


def create_session(user_id: int, db_path: Path = DEFAULT_DB_PATH) -> str:
    """Issue a token for a user the backend has already authenticated."""
    init_db(db_path)
    token = secrets.token_urlsafe(32)
    expires_at = int(time.time()) + SESSION_TTL_SECONDS
    with closing(get_connection(db_path)) as db:
        db.execute(
            "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
            (_token_hash(token), user_id, expires_at),
        )
        db.commit()
    return token


def session_user_id(token: str, db_path: Path = DEFAULT_DB_PATH) -> int | None:
    """Return the session owner, or None for an unknown or expired token."""
    if not token:
        return None
    init_db(db_path)
    with closing(get_connection(db_path)) as db:
        row = db.execute(
            "SELECT user_id FROM sessions WHERE token_hash = ? AND expires_at > ?",
            (_token_hash(token), int(time.time())),
        ).fetchone()
    return int(row[0]) if row is not None else None


def delete_session(token: str, db_path: Path = DEFAULT_DB_PATH) -> None:
    """Revoke this session without logging the user out of other sessions."""
    init_db(db_path)
    with closing(get_connection(db_path)) as db:
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))
        db.commit()