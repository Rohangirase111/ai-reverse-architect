"""Read a public GitHub repository through the GitHub API. Static reading only: nothing is run.

Reads a small fixed set of files (README, dependency files, and a few entry files).
Skips dependency and build folders, large files, and binary files. Hides secret-looking text.
Without a GitHub token, GitHub allows about 60 API requests per hour, so each run makes few requests.
"""
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import urlsplit

from backend.agents.safety import UnsafeAddressError, redact_secrets, validate_public_url

API_BASE = "https://api.github.com"
USER_AGENT = "AIReverseArchitect-Student/0.1"
TIMEOUT_SECONDS = 10
MAX_LISTING_BYTES = 1_000_000
MAX_FILE_BYTES = 100_000
MAX_FILES = 8
MAX_TOTAL_CHARS = 40_000
ALLOWED_FILE_HOSTS = {"raw.githubusercontent.com", "api.github.com", "github.com"}

REPO_URL_PATTERN = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")
SKIP_FOLDERS = {
    ".git", ".venv", "venv", "env", "node_modules", "__pycache__", "dist",
    "build", "vendor", "coverage", ".next", "storage", "_share_for_ai",
}
ENTRY_FOLDERS = {"backend", "src", "app", "api"}
ROOT_FILES = {
    "README.md", "README.rst", "README.txt", "README", "requirements.txt",
    "pyproject.toml", "package.json", "Dockerfile", "docker-compose.yml",
}
ENTRY_FILE_NAMES = {
    "main.py", "app.py", "manage.py", "routes.py", "models.py", "schemas.py",
    "server.js", "index.js", "App.tsx", "main.tsx",
}
TEXT_EXTENSIONS = (
    ".md", ".rst", ".txt", ".py", ".ts", ".tsx", ".js", ".jsx", ".json",
    ".toml", ".yml", ".yaml", ".cfg", ".ini",
)


class RepoReadError(Exception):
    """A readable message for the user, such as 'The repository was not found.'"""


@dataclass
class RepoFile:
    path: str
    text: str
    source_url: str


def parse_repo_url(url: str) -> tuple[str, str]:
    """Return (owner, repository) from a GitHub address, or raise RepoReadError."""
    match = REPO_URL_PATTERN.match(url.strip())
    if match is None:
        raise RepoReadError("Use a GitHub address in the form https://github.com/owner/repository.")
    return match.group(1), match.group(2)


def _is_skipped(path: str) -> bool:
    return any(part in SKIP_FOLDERS for part in path.split("/"))


def select_repo_files(entries: list[dict]) -> list[dict]:
    """Choose which GitHub file entries to read. Input comes from the GitHub contents API."""
    files = [e for e in entries if e.get("type") == "file" and not _is_skipped(e.get("path", ""))]
    files = [e for e in files if (e.get("size") or 0) <= MAX_FILE_BYTES]
    name_ok = lambda e: e.get("name") in ROOT_FILES or e.get("name", "").endswith(TEXT_EXTENSIONS)
    files = [e for e in files if name_ok(e)]
    chosen: list[dict] = []
    for e in files:
        if e.get("path") == e.get("name") and e.get("name") in ROOT_FILES:
            chosen.append(e)
    for e in files:
        if e.get("name") in ENTRY_FILE_NAMES and e not in chosen:
            chosen.append(e)
    return chosen[:MAX_FILES]


def _fetch(url: str, max_bytes: int) -> bytes:
    """Download a URL after the safety check. Returns at most max_bytes + 1 bytes."""
    try:
        validate_public_url(url)
    except UnsafeAddressError as exc:
        raise RepoReadError(str(exc)) from exc
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json, text/plain, */*"}
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return response.read(max_bytes + 1)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise RepoReadError("The repository or file was not found. It may be private.") from exc
        if exc.code in (403, 429):
            raise RepoReadError("GitHub refused the request (rate limit or access). Try again later.") from exc
        raise RepoReadError(f"GitHub returned status {exc.code}.") from exc
    except (urllib.error.URLError, OSError) as exc:
        raise RepoReadError("GitHub could not be reached.") from exc


def _list_folder(owner: str, repo: str, folder: str = "") -> list[dict]:
    """Return the GitHub listing for the repository root, or for one folder."""
    suffix = f"/{folder}" if folder else ""
    data = _fetch(f"{API_BASE}/repos/{owner}/{repo}/contents{suffix}", MAX_LISTING_BYTES)
    if len(data) > MAX_LISTING_BYTES:
        raise RepoReadError("The folder listing is too large to read.")
    try:
        items = json.loads(data.decode("utf-8", errors="replace"))
    except ValueError as exc:
        raise RepoReadError("GitHub returned an unexpected response.") from exc
    if not isinstance(items, list):
        raise RepoReadError("GitHub returned an unexpected response.")
    return items


def read_public_repo(url: str) -> list[RepoFile]:
    """Read the important files of a public repository. Raises RepoReadError with a readable message."""
    owner, repo = parse_repo_url(url)
    root = _list_folder(owner, repo)
    entries = list(root)
    for item in root:
        if item.get("type") == "dir" and item.get("name") in ENTRY_FOLDERS:
            entries.extend(_list_folder(owner, repo, item["name"]))
    files: list[RepoFile] = []
    total = 0
    for entry in select_repo_files(entries):
        download_url = entry.get("download_url")
        if not download_url or urlsplit(download_url).hostname not in ALLOWED_FILE_HOSTS:
            continue
        data = _fetch(download_url, MAX_FILE_BYTES)
        if len(data) > MAX_FILE_BYTES:
            continue
        room = MAX_TOTAL_CHARS - total
        if room <= 0:
            break
        text = redact_secrets(data.decode("utf-8", errors="replace"))[:room]
        total += len(text)
        files.append(
            RepoFile(path=entry["path"], text=text, source_url=entry.get("html_url") or download_url)
        )
    if not files:
        raise RepoReadError("No readable text files were found in this repository.")
    return files


def repo_files_to_evidence(files: list[RepoFile]) -> list[dict]:
    """One evidence item per file, with the file path and link, so every claim can be traced."""
    return [
        {
            "evidence_id": f"ev_repo_{index}",
            "source_type": "repository",
            "description": f"File {f.path}:\n{f.text}"[:4000],
            "source_reference": f.source_url,
        }
        for index, f in enumerate(files, start=1)
    ]