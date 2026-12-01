"""Evidence without a source link (for example the user's own description) is not treated as an unread source."""
from backend.agents.validator_agent import validator_agent


def _problems(evidence):
    state = {
        "analysis": {
            "summary": "A small loan prediction project.",
            "application_model": {"evidence": evidence, "features": [], "components": []},
        },
        "website": {"status": "skipped"},
        "repository": {
            "status": "done",
            "source_url": "https://github.com/example/project",
            "files": ["README.md"],
            "evidence": [{"evidence_id": "R1", "source_reference": "README.md"}],
            "file_guide": [],
            "reading_order": [],
            "flow": [],
            "glossary": [],
        },
        "security": {"concerns": []},
        "journeys": {"items": []},
        "repo_url": "https://github.com/example/project",
    }
    return validator_agent(state)["validation"]["problems"]


def test_description_evidence_without_a_link_is_not_reported():
    evidence = [
        {"evidence_id": "D1", "source_type": "description", "description": "A loan app.", "source_reference": ""},
    ]
    assert not any("cites a source" in problem for problem in _problems(evidence))


def test_evidence_pointing_to_an_unread_source_is_reported():
    evidence = [
        {"evidence_id": "X1", "source_type": "repository", "description": "x", "source_reference": "secret.py"},
    ]
    assert any("cites a source that was not read" in problem for problem in _problems(evidence))