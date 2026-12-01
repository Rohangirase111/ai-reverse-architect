"""Tests for saving and reading agent runs per user. Each test uses its own temporary database."""

from backend.database import get_connection, init_db
from backend.services import agent_store


def _make_user(db_path, email: str) -> int:
    connection = get_connection(db_path)
    try:
        cursor = connection.execute(
            "INSERT INTO users (email, display_name, password_hash) VALUES (?, ?, ?)",
            (email, "Test Student", "not-a-real-hash"),
        )
        connection.commit()
        return int(cursor.lastrowid)
    finally:
        connection.close()


def test_saved_run_is_listed_for_its_owner(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)
    user_id = _make_user(db_path, "one@example.com")

    run_id = agent_store.save_run(user_id, "Loan App", "complete", '{"status": "complete"}', db_path)
    runs = agent_store.list_runs(user_id, db_path)

    assert len(runs) == 1
    assert runs[0]["id"] == run_id
    assert runs[0]["app_name"] == "Loan App"
    assert runs[0]["status"] == "complete"


def test_users_cannot_read_each_others_runs(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)
    owner_id = _make_user(db_path, "owner@example.com")
    other_id = _make_user(db_path, "other@example.com")
    run_id = agent_store.save_run(owner_id, "Loan App", "complete", "{}", db_path)

    assert agent_store.get_run_json(other_id, run_id, db_path) is None
    assert agent_store.list_runs(other_id, db_path) == []
    assert agent_store.get_run_json(owner_id, run_id, db_path) == "{}"


def test_daily_count_only_counts_the_last_24_hours(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)
    user_id = _make_user(db_path, "count@example.com")
    now = 1_000_000
    agent_store.save_run(
        user_id, "Old run", "complete", "{}", db_path, now=now - agent_store.ONE_DAY_SECONDS - 10
    )
    agent_store.save_run(user_id, "New run", "complete", "{}", db_path, now=now - 5)

    assert agent_store.count_runs_today(user_id, db_path, now=now) == 1


def test_get_run_returns_the_saved_json(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)
    user_id = _make_user(db_path, "json@example.com")
    saved = '{"status": "insufficient_evidence"}'
    run_id = agent_store.save_run(user_id, "Shop", "insufficient_evidence", saved, db_path)

    assert agent_store.get_run_json(user_id, run_id, db_path) == saved
    assert agent_store.get_run_json(user_id, run_id + 100, db_path) is None