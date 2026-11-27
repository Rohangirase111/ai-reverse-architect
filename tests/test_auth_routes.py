"""HTTP login tests use a temporary database, never storage/app.db."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import backend.api.auth_routes as auth_routes
from backend.main import app

AUTH = "/api/v1/auth"


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(auth_routes, "DB_PATH", tmp_path / "test.db")
    return TestClient(app)


def _register(client: TestClient, email: str = "a@example.com") -> str:
    response = client.post(
        f"{AUTH}/register",
        json={"email": email, "display_name": "Ann", "password": "longpass123"},
    )
    assert response.status_code == 201
    return response.json()["token"]


def test_register_me_logout_flow(client: TestClient) -> None:
    token = _register(client)
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get(f"{AUTH}/me", headers=headers).json()["email"] == "a@example.com"
    assert client.post(f"{AUTH}/logout", headers=headers).status_code == 204
    assert client.get(f"{AUTH}/me", headers=headers).status_code == 401


def test_login_with_correct_password_returns_token(client: TestClient) -> None:
    _register(client)
    response = client.post(
        f"{AUTH}/login", json={"email": "a@example.com", "password": "longpass123"}
    )
    assert response.status_code == 200
    assert response.json()["user"]["email"] == "a@example.com"


def test_wrong_password_is_401(client: TestClient) -> None:
    _register(client)
    response = client.post(
        f"{AUTH}/login", json={"email": "a@example.com", "password": "wrong-pass"}
    )
    assert response.status_code == 401


def test_me_without_token_is_401(client: TestClient) -> None:
    assert client.get(f"{AUTH}/me").status_code == 401


def test_duplicate_register_is_400(client: TestClient) -> None:
    _register(client)
    response = client.post(
        f"{AUTH}/register",
        json={"email": "A@example.com", "display_name": "Ann", "password": "longpass123"},
    )
    assert response.status_code == 400