"""Tests for the report download routes. Login is replaced by a fake so no database is needed."""

from fastapi.testclient import TestClient

from backend.api import report_routes
from backend.main import app

client = TestClient(app)

MINIMAL = {
    "app_name": "Loan Approval Test",
    "status": "complete",
    "trace": [],
    "analysis": None,
}


def test_report_needs_login():
    response = client.post("/api/v1/agent-reports/markdown", json=MINIMAL)
    assert response.status_code == 401


def test_logged_in_user_gets_markdown(monkeypatch):
    monkeypatch.setattr(report_routes, "session_user_id", lambda token, db_path: 1)
    response = client.post(
        "/api/v1/agent-reports/markdown",
        json=MINIMAL,
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert 'attachment; filename="report.md"' in response.headers["content-disposition"]
    assert "Loan Approval Test" in response.text


def test_incomplete_result_is_rejected(monkeypatch):
    monkeypatch.setattr(report_routes, "session_user_id", lambda token, db_path: 1)
    response = client.post(
        "/api/v1/agent-reports/json",
        json={"status": "complete"},
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 422