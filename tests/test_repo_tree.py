"""Tests for choosing repository files. No network is used: the file lists are made up here."""
from backend.agents.repo_reader import select_repo_files


def _entry(path: str, size: int = 100) -> dict:
    name = path.split("/")[-1]
    return {
        "type": "file",
        "name": name,
        "path": path,
        "size": size,
        "download_url": f"https://raw.githubusercontent.com/owner/repo/main/{path}",
        "html_url": f"https://github.com/owner/repo/blob/main/{path}",
    }


def _chosen_paths(entries: list[dict]) -> list[str]:
    return [entry["path"] for entry in select_repo_files(entries)]


def test_source_files_in_nested_folders_are_chosen():
    paths = _chosen_paths([_entry("README.md"), _entry("src/flask/app.py"), _entry("src/flask/cli.py")])
    assert "README.md" in paths
    assert "src/flask/app.py" in paths
    assert "src/flask/cli.py" in paths


def test_test_files_come_after_source_files():
    paths = _chosen_paths([_entry("tests/test_app.py"), _entry("src/flask/helpers.py")])
    assert paths.index("src/flask/helpers.py") < paths.index("tests/test_app.py")


def test_skipped_folders_are_not_chosen():
    paths = _chosen_paths([
        _entry(".venv/lib/site.py"),
        _entry("node_modules/pkg/index.js"),
        _entry("src/main.py"),
    ])
    assert paths == ["src/main.py"]


def test_test_app_py_is_not_taken_as_an_entry_file():
    paths = _chosen_paths([_entry("tests/test_apps/cliapp/app.py"), _entry("src/flask/app.py")])
    assert paths.index("src/flask/app.py") < paths.index("tests/test_apps/cliapp/app.py")