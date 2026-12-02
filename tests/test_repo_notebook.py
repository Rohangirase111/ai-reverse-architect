import json

from backend.agents.repo_reader import (
    MAX_CHUNK_CHARS,
    RepoFile,
    notebook_code_text,
    repo_files_to_evidence,
    select_repo_files,
)


def _notebook(cells):
    return json.dumps({"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5})


def test_notebook_keeps_code_and_notes_but_not_outputs():
    raw = _notebook([
        {"cell_type": "markdown", "source": ["# Loan model\n", "Predicts approval."], "metadata": {}},
        {
            "cell_type": "code",
            "source": ["import pandas as pd\n", "df = pd.read_csv('data.csv')"],
            "metadata": {},
            "outputs": [{"output_type": "display_data", "data": {"image/png": "AAAA"}}],
            "execution_count": 1,
        },
    ])
    text = notebook_code_text(raw)
    assert "import pandas as pd" in text
    assert "Predicts approval." in text
    assert "AAAA" not in text


def test_notebook_with_invalid_json_gives_empty_text():
    assert notebook_code_text("not json") == ""


def test_large_notebook_is_selected_and_binary_model_is_not():
    entries = [
        {"name": "README.md", "path": "README.md", "type": "file", "size": 4000},
        {"name": "model.ipynb", "path": "model.ipynb", "type": "file", "size": 600_000},
        {"name": "model.pkl", "path": "model.pkl", "type": "file", "size": 4_000_000},
    ]
    names = [entry["name"] for entry in select_repo_files(entries)]
    assert "model.ipynb" in names
    assert "model.pkl" not in names


def test_long_file_is_split_into_chunks_and_keeps_all_text():
    text = "x" * (MAX_CHUNK_CHARS * 2 + 500)
    url = "https://github.com/owner/repo/blob/main/app.py"
    evidence = repo_files_to_evidence([RepoFile(path="app.py", text=text, source_url=url)])
    assert len(evidence) >= 3
    assert all(len(item["description"]) <= MAX_CHUNK_CHARS for item in evidence)
    assert all(item["source_reference"] == url for item in evidence)
    assert sum(item["description"].count("x") for item in evidence) == len(text)