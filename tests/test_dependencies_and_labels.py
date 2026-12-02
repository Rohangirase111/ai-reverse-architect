"""Tests for the dependency list and the label fill. Plain Python, no AI."""
from backend.agents.architecture_agent import _with_filled_labels
from backend.agents.dependencies import read_dependencies


PYPROJECT = """[project]
name = "flask"
dependencies = [
  "Werkzeug>=3.1.0",
  "Jinja2>=3.1.2",
  "importlib-metadata>=3.6.0; python_version < '3.10'",
]

[project.optional-dependencies]
async = ["asgiref>=3.2"]
"""


def _evidence(reference: str, text: str) -> dict:
    return {
        "evidence_id": "E1",
        "source_type": "repository",
        "description": text,
        "source_reference": reference,
    }


def test_requirements_lines_are_listed():
    text = "# comment\nnumpy==1.26.4\npandas>=2.0\n\nscikit-learn\n-r other.txt\n"
    repo = {"evidence": [_evidence("https://github.com/x/y/blob/main/requirements.txt", text)]}
    items = read_dependencies(repo)
    assert [item["text"] for item in items] == ["numpy==1.26.4", "pandas>=2.0", "scikit-learn"]
    assert all(item["label"] == "observed" for item in items)


def test_pyproject_dependencies_are_listed():
    repo = {"evidence": [_evidence("https://github.com/x/y/blob/main/pyproject.toml", PYPROJECT)]}
    texts = [item["text"] for item in read_dependencies(repo)]
    assert texts == [
        "Werkzeug>=3.1.0",
        "Jinja2>=3.1.2",
        "importlib-metadata>=3.6.0; python_version < '3.10'",
    ]


def test_other_files_and_headers_are_ignored():
    repo = {
        "evidence": [
            _evidence("README.md", "numpy==1.26.4"),
            _evidence("requirements.txt", "File: requirements.txt\nflask==3.0.0\n"),
        ]
    }
    assert [item["text"] for item in read_dependencies(repo)] == ["flask==3.0.0"]


def test_missing_labels_are_filled_as_inferred():
    analysis = {
        "application_model": {
            "features": [{"name": "Login", "claim_type": None}],
            "components": [{"name": "API", "claim_type": "observed"}, {"name": "DB"}],
        }
    }
    model = _with_filled_labels(analysis)["application_model"]
    assert model["features"][0]["claim_type"] == "inferred"
    assert model["components"][0]["claim_type"] == "observed"
    assert model["components"][1]["claim_type"] == "inferred"