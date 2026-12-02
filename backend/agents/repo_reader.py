"""Read a public GitHub repository through the GitHub API. Static reading only: nothing is run.
Two requests find the default branch and the full file list. Then the most useful files are read:
the README, dependency files, entry files, Jupyter notebooks (code and note cells only, never outputs),
source code at any folder depth (test code last), and the column names of CSV files (never the data rows).
Skips dependency and build folders, large files and binary files. Hides secret-looking text.
Without a GitHub token, GitHub allows about 60 API requests per hour, so each run makes few requests:
two for the repository and its file list, then one per file read.
"""
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import quote, urlsplit


from backend.agents.safety import UnsafeAddressError, redact_secrets, validate_public_url


API_BASE = "https://api.github.com"
USER_AGENT = "AIReverseArchitect-Student/0.1"
TIMEOUT_SECONDS = 10
MAX_LISTING_BYTES = 1_000_000
MAX_TREE_BYTES = 5_000_000  # the file list of a large repository can be big
MAX_FILE_BYTES = 100_000
MAX_NOTEBOOK_BYTES = 2_000_000  # notebooks hold large outputs, so the raw file is bigger
MAX_CSV_HEADER_BYTES = 2_000  # only the first line of a CSV is read
MAX_FILES = 12
MAX_TOTAL_CHARS = 80_000
MAX_CHARS_PER_FILE = 15_000  # one large file must not use the whole budget
MAX_CHUNK_CHARS = 4_000  # the architecture agent reads at most this much per evidence item
CHUNK_BODY_CHARS = MAX_CHUNK_CHARS - 200  # room left for the file name line
ALLOWED_FILE_HOSTS = {"raw.githubusercontent.com", "api.github.com", "github.com"}
REPO_URL_PATTERN = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")
BRANCH_PATTERN = re.compile(r"^[A-Za-z0-9_./-]+$")
SKIP_FOLDERS = {
    ".git", ".venv", "venv", "env", "node_modules", "__pycache__", "dist",
    "build", "vendor", "coverage", ".next", "storage", "_share_for_ai",
}
SOURCE_FOLDERS = {"src", "backend", "app", "api", "lib"}
TEST_FOLDERS = {"tests", "test"}
ROOT_FILES = {
    "README.md", "README.rst", "README.txt", "README", "requirements.txt",
    "pyproject.toml", "package.json", "Dockerfile", "docker-compose.yml",
}
ENTRY_FILE_NAMES = {
    "main.py", "app.py", "manage.py", "routes.py", "models.py", "schemas.py", "database.py", "agent_store.py", "agent_routes.py", "auth_routes.py", "report_routes.py",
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



def _is_test_file(entry: dict) -> bool:
    folders = entry.get("path", "").split("/")[:-1]
    return any(folder in TEST_FOLDERS for folder in folders) or entry.get("name", "").startswith("test_")



def _depth_order(entry: dict) -> tuple:
    """Sort key: main code before test code, source folders first, shallow folders before deep ones, then path."""
    path = entry.get("path", "")
    in_source = any(part in SOURCE_FOLDERS for part in path.split("/")[:-1])
    return (_is_test_file(entry), not in_source, path.count("/"), path)



def select_repo_files(entries: list[dict]) -> list[dict]:
    """Choose which GitHub file entries to read, most useful first. Input comes from the GitHub tree API."""
    files = [e for e in entries if e.get("type") == "file" and not _is_skipped(e.get("path", ""))]
    files = [e for e in files if _within_size(e) and _is_readable(e)]
    ordered = sorted(files, key=_depth_order)
    chosen: list[dict] = []
    _add_matching(ordered, chosen, lambda e: e.get("path") == e.get("name") and e.get("name") in ROOT_FILES)
    _add_matching(ordered, chosen, lambda e: e.get("name") in ENTRY_FILE_NAMES and not _is_test_file(e))
    _add_matching(ordered, chosen, lambda e: e.get("name", "").endswith(NOTEBOOK_EXTENSION))
    _add_matching(ordered, chosen, lambda e: e.get("name", "").endswith(CODE_EXTENSIONS))
    _add_matching(
        ordered,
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



def _fetch_json(url: str, max_bytes: int):
    """Download a GitHub API response and read it as JSON. Raises RepoReadError if too large or not JSON."""
    data = _fetch(url, max_bytes)
    if len(data) > max_bytes:
        raise RepoReadError("A GitHub response was too large to read.")
    try:
        return json.loads(data.decode("utf-8", errors="replace"))
    except ValueError as exc:
        raise RepoReadError("GitHub returned an unexpected response.") from exc



def _repo_file_entries(owner: str, repo: str) -> list[dict]:
    """One request for the repository details (to find the default branch), one for the full file list.
    Returns one entry per file, in the same shape the selection code uses.
    """
    info = _fetch_json(f"{API_BASE}/repos/{owner}/{repo}", MAX_LISTING_BYTES)
    branch = info.get("default_branch") if isinstance(info, dict) else None
    if not isinstance(branch, str) or not BRANCH_PATTERN.match(branch):
        raise RepoReadError("GitHub did not give a usable default branch for this repository.")
    branch_part = quote(branch, safe="/")
    tree = _fetch_json(
        f"{API_BASE}/repos/{owner}/{repo}/git/trees/{branch_part}?recursive=1", MAX_TREE_BYTES
    )
    items = tree.get("tree") if isinstance(tree, dict) else None
    if not isinstance(items, list):
        raise RepoReadError("GitHub returned an unexpected response.")
    entries: list[dict] = []
    for item in items:
        if not isinstance(item, dict) or item.get("type") != "blob":
            continue
        path = str(item.get("path", ""))
        if not path:
            continue
        path_part = quote(path)
        entries.append({
            "type": "file",
            "name": path.split("/")[-1],
            "path": path,
            "size": item.get("size") or 0,
            "download_url": f"https://raw.githubusercontent.com/{owner}/{repo}/{branch_part}/{path_part}",
            "html_url": f"https://github.com/{owner}/{repo}/blob/{branch_part}/{path_part}",
        })
    return entries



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
    files: list[RepoFile] = []
    total = 0
    for entry in select_repo_files(_repo_file_entries(owner, repo)):
        download_url = entry.get("download_url")
        if not download_url or urlsplit(download_url).hostname not in ALLOWED_FILE_HOSTS:
            continue
        room = MAX_TOTAL_CHARS - total
        if room <= 0:
            break
        text = redact_secrets(_entry_text(download_url, entry.get("name", "")))[:min(room, MAX_CHARS_PER_FILE)]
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