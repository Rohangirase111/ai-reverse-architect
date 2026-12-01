"""Tests for the daily run limit and per-user saved runs.

Each test uses its own temporary database and never calls Gemini.
"""

import pytest
from fastapi.testclient import TestClient

from backend.api import agent_routes, auth_routes
from backend.database import get_connection, init_db
from backend.main import app
from backend.services import agent_store

TOKENS = {"token-one": 1, "token-two": 2}
AUTH_ONE = {"Authorization": "Bearer token-one"}
AUTH_TWO = {"Authorization": "Bearer token-two"}
BODY = {
    "app_name": "Loan App",
    "description": "",
    "website_url": "https://example.com",
    "repo_url": "",
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    init_db(db_path)
    connection = get_connection(db_path)
    try:
        connection.execute(
            "INSERT INTO users (id, email, display_name, password_hash) VALUES (1, 'one@example.com', 'One', 'x')"
        )
        connection.execute(
            "INSERT INTO users (id, email, display_name, password_hash) VALUES (2, 'two@example.com', 'Two', 'x')"
        )
        connection.commit()
    finally:
        connection.close()
    monkeypatch.setattr(auth_routes, "DB_PATH", db_path)
    monkeypatch.setattr(agent_routes, "session_user_id", lambda token, path: TOKENS.get(token))
    return TestClient(app), db_path


def test_sixth_run_in_a_day_is_refused_before_any_ai_call(client, monkeypatch):
    test_client, db_path = client
    for _ in range(agent_store.DAILY_RUN_LIMIT):
        agent_store.save_run(1, "Loan App", "complete", "{}", db_path)
    calls = []

    def fake_run(request):
        calls.append(request)
        raise AssertionError("The AI workflow must not run when the limit is reached.")

    monkeypatch.setattr(agent_routes, "run_agent_analysis", fake_run)
    response = test_client.post("/api/v1/agent-analyses", json=BODY, headers=AUTH_ONE)

    assert response.status_code == 429
    assert calls == []


def test_failed_run_still_uses_one_of_the_daily_runs(client, monkeypatch):
    test_client, db_path = client

    def broken_run(request):
        raise RuntimeError("simulated failure")

    monkeypatch.setattr(agent_routes, "run_agent_analysis", broken_run)
    with pytest.raises(RuntimeError):
        test_client.post("/api/v1/agent-analyses", json=BODY, headers=AUTH_ONE)

    assert agent_store.count_runs_today(1, db_path) == 1


def test_user_sees_only_their_own_saved_runs(client):
    test_client, db_path = client
    run_id = agent_store.save_run(1, "Owner App", "complete", '{"status": "complete"}', db_path)

    listed = test_client.get("/api/v1/agent-runs", headers=AUTH_TWO)
    assert listed.status_code == 200
    assert listed.json() == []

    other_open = test_client.get(f"/api/v1/agent-runs/{run_id}", headers=AUTH_TWO)
    assert other_open.status_code == 404

    owner_open = test_client.get(f"/api/v1/agent-runs/{run_id}", headers=AUTH_ONE)
    assert owner_open.status_code == 200
    assert owner_open.json() == {"status": "complete"}


def test_saved_runs_need_login(client):
    test_client, _ = client

    assert test_client.get("/api/v1/agent-runs").status_code == 401