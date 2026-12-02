"""Read a public GitHub repository through the GitHub API. Static reading only: nothing is run.
Reads a small fixed set of files: the README, dependency files, entry files, Jupyter notebooks
(code and note cells only, never outputs), other code files, and the column names of CSV files
(never the data rows). Skips dependency and build folders, large files and binary files.
Hides secret-looking text. Without a GitHub token, GitHub allows about 60 API requests per hour,
so each run makes few requests.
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
MAX_NOTEBOOK_BYTES = 2_000_000  # notebooks hold large outputs, so the raw file is bigger
MAX_CSV_HEADER_BYTES = 2_000  # only the first line of a CSV is read
MAX_FILES = 12
MAX_TOTAL_CHARS = 40_000
MAX_CHUNK_CHARS = 4_000  # the architecture agent reads at most this much per evidence item
CHUNK_BODY_CHARS = MAX_CHUNK_CHARS - 200  # room left for the file name line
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
NOTEBOOK_EXTENSION = ".ipynb"
CSV_EXTENSION = ".csv"
CODE_EXTENSIONS = (".py", ".ts", ".tsx", ".js", ".jsx")
READABLE_EXTENSIONS = TEXT_EXTENSIONS + (NOTEBOOK_EXTENSION, CSV_EXTENSION)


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


def _within_size(entry: dict) -> bool:
    """Notebooks and CSV files may be larger, because only part of them is read."""
    name = entry.get("name", "")
    size = entry.get("size") or 0
    if name.endswith(NOTEBOOK_EXTENSION):
        return size <= MAX_NOTEBOOK_BYTES
    if name.endswith(CSV_EXTENSION):
        return True
    return size <= MAX_FILE_BYTES


def _is_readable(entry: dict) -> bool:
    name = entry.get("name", "")
    return name in ROOT_FILES or name.endswith(READABLE_EXTENSIONS)


def _add_matching(files: list[dict], chosen: list[dict], wanted) -> None:
    for entry in files:
        if entry not in chosen and wanted(entry):
            chosen.append(entry)


def select_repo_files(entries: list[dict]) -> list[dict]:
    """Choose which GitHub file entries to read, most useful first. Input comes from the GitHub contents API."""
    files = [e for e in entries if e.get("type") == "file" and not _is_skipped(e.get("path", ""))]
    files = [e for e in files if _within_size(e) and _is_readable(e)]
    chosen: list[dict] = []
    _add_matching(files, chosen, lambda e: e.get("path") == e.get("name") and e.get("name") in ROOT_FILES)
    _add_matching(files, chosen, lambda e: e.get("name") in ENTRY_FILE_NAMES)
    _add_matching(files, chosen, lambda e: e.get("name", "").endswith(NOTEBOOK_EXTENSION))
    _add_matching(files, chosen, lambda e: e.get("name", "").endswith(CODE_EXTENSIONS))
    _add_matching(
        files,
        chosen,
        lambda e: e.get("name", "").endswith(CSV_EXTENSION) and e.get("path") == e.get("name"),
    )
    return chosen[:MAX_FILES]


def notebook_code_text(raw: str) -> str:
    """Pull the code and the note cells out of a Jupyter notebook.
    Outputs are left out: they can hold large images and data, and they are not code.
    Returns '' if the notebook is not valid JSON.
    """
    try:
        notebook = json.loads(raw)
    except ValueError:
        return ""
    cells = notebook.get("cells", []) if isinstance(notebook, dict) else []
    parts: list[str] = []
    for cell in cells:
        if not isinstance(cell, dict):
            continue
        kind = cell.get("cell_type")
        if kind not in ("code", "markdown"):
            continue
        source = cell.get("source", "")
        text = "".join(source) if isinstance(source, list) else str(source)
        text = text.strip()
        if not text:
            continue
        label = "Code cell" if kind == "code" else "Note cell"
        parts.append(f"{label}:\n{text}")
    return "\n\n".join(parts)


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


def _entry_text(download_url: str, name: str) -> str:
    """Download one chosen file and return the text to use. Returns '' if the file is too large."""
    if name.endswith(CSV_EXTENSION):
        data = _fetch(download_url, MAX_CSV_HEADER_BYTES)
        lines = data.decode("utf-8", errors="replace").splitlines()
        if not lines:
            return ""
        return "Column names (first line of the CSV file; data rows are not read): " + lines[0][:500]
    if name.endswith(NOTEBOOK_EXTENSION):
        data = _fetch(download_url, MAX_NOTEBOOK_BYTES)
        if len(data) > MAX_NOTEBOOK_BYTES:
            return ""
        return notebook_code_text(data.decode("utf-8", errors="replace"))
    data = _fetch(download_url, MAX_FILE_BYTES)
    if len(data) > MAX_FILE_BYTES:
        return ""
    return data.decode("utf-8", errors="replace")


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
        room = MAX_TOTAL_CHARS - total
        if room <= 0:
            break
        text = redact_secrets(_entry_text(download_url, entry.get("name", "")))[:room]
        if not text.strip():
            continue
        total += len(text)
        files.append(
            RepoFile(path=entry["path"], text=text, source_url=entry.get("html_url") or download_url)
        )
    if not files:
        raise RepoReadError("No readable text files were found in this repository.")
    return files


def repo_files_to_evidence(files: list[RepoFile]) -> list[dict]:
    """Split each file into chunks, one evidence item per chunk, all with the file path and link.
    A long file such as a notebook is therefore not cut off after the first few thousand characters.
    """
    evidence: list[dict] = []
    for index, repo_file in enumerate(files, start=1):
        pieces = [
            repo_file.text[start:start + CHUNK_BODY_CHARS]
            for start in range(0, len(repo_file.text), CHUNK_BODY_CHARS)
        ] or [""]
        for part, piece in enumerate(pieces, start=1):
            title = f"File {repo_file.path}" if part == 1 else f"File {repo_file.path} (part {part})"
            evidence.append({
                "evidence_id": f"ev_repo_{index}" if part == 1 else f"ev_repo_{index}_{part}",
                "source_type": "repository",
                "description": f"{title}:\n{piece}",
                "source_reference": repo_file.source_url,
            })
    return evidence