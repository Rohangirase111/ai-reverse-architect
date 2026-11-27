"""Safety tests for the website and repository readers. These tests make no internet calls."""
import pytest

from backend.agents.repo_reader import RepoReadError, parse_repo_url, select_repo_files
from backend.agents.safety import UnsafeAddressError, redact_secrets, validate_public_url
from backend.agents.website_reader import html_to_page


@pytest.mark.parametrize(
    "url",
    [
        "ftp://93.184.216.34/file",
        "file:///C:/Windows/win.ini",
        "http://localhost:8000/",
        "http://127.0.0.1/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/",
        "http://192.168.1.1/",
        "http://[::1]/",
        "http://server.internal/",
        "",
    ],
)
def test_unsafe_urls_are_rejected(url: str) -> None:
    with pytest.raises(UnsafeAddressError):
        validate_public_url(url)


def test_public_ip_address_is_accepted() -> None:
    assert validate_public_url("https://93.184.216.34/") == "https://93.184.216.34/"


def test_secrets_are_redacted() -> None:
    text = "key AIza" + "A" * 35 + " and password = hunter2"
    result = redact_secrets(text)
    assert "AIza" not in result
    assert "hunter2" not in result
    assert "[REDACTED]" in result


def test_html_skips_scripts_and_keeps_visible_text() -> None:
    html = (
        "<html><head><title>My App</title><script>var secret = 1;</script></head>"
        "<body><h1>Welcome</h1><p>Log in to see tasks.</p>"
        "<style>p{}</style></body></html>"
    )
    page = html_to_page("https://example.com/", html)
    assert page.title == "My App"
    assert page.headings == ["Welcome"]
    assert "Log in to see tasks." in page.text
    assert "var secret" not in page.text
    assert "p{}" not in page.text


def test_github_url_parsing() -> None:
    assert parse_repo_url("https://github.com/owner/repo") == ("owner", "repo")
    assert parse_repo_url("https://github.com/owner/repo.git") == ("owner", "repo")
    with pytest.raises(RepoReadError):
        parse_repo_url("https://gitlab.com/owner/repo")


def test_selection_skips_dependency_folders_and_prefers_readme() -> None:
    entries = [
        {"name": "README.md", "path": "README.md", "type": "file", "size": 100, "download_url": "u1"},
        {"name": "node_modules", "path": "node_modules", "type": "dir"},
        {"name": "main.py", "path": "backend/main.py", "type": "file", "size": 200, "download_url": "u2"},
        {"name": "lib.py", "path": "node_modules/pkg/lib.py", "type": "file", "size": 50, "download_url": "u3"},
        {"name": "main.py", "path": "node_modules/x/main.py", "type": "file", "size": 10, "download_url": "u6"},
        {"name": "logo.png", "path": "logo.png", "type": "file", "size": 50, "download_url": "u4"},
        {"name": "big.py", "path": "backend/big.py", "type": "file", "size": 999999, "download_url": "u5"},
    ]
    chosen = [e["path"] for e in select_repo_files(entries)]
    assert chosen == ["README.md", "backend/main.py"]