"""Offline tests for the CORS origin list. No network calls."""
from backend.main import LOCAL_ORIGINS, allowed_origins


def test_extra_origins_are_added_without_duplicates_or_wildcards(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://demo.vercel.app/, http://localhost:5173, ,*")
    origins = allowed_origins()
    assert "https://demo.vercel.app" in origins
    assert origins.count("http://localhost:5173") == 1
    assert "*" not in origins


def test_local_origins_are_kept_when_no_env_is_set(monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    assert allowed_origins() == LOCAL_ORIGINS