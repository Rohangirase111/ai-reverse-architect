"""Tests for the validator's checks on the features and components the architecture step lists."""
from backend.agents.validator_agent import validator_agent


def _state(features=None, components=None, evidence=None):
    model = {
        "evidence": evidence if evidence is not None else [
            {"evidence_id": "R1", "source_reference": "README.md"},
        ],
        "features": features or [],
        "components": components or [],
    }
    return {
        "analysis": {"summary": "A small loan prediction project.", "application_model": model},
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


def _problems(state):
    return validator_agent(state)["validation"]["problems"]


def test_linked_feature_has_no_model_problems():
    state = _state(features=[
        {"feature_id": "F1", "name": "Loan prediction", "claim_type": "inferred", "evidence_ids": ["R1"]},
    ])
    assert _problems(state) == []


def test_feature_without_a_source_is_reported():
    state = _state(features=[
        {"feature_id": "F1", "name": "Loan prediction", "claim_type": "unknown", "evidence_ids": []},
    ])
    assert any("Feature 1 (Loan prediction) names no source." in p for p in _problems(state))


def test_evidence_from_an_unread_source_is_reported():
    state = _state(evidence=[{"evidence_id": "R1", "source_reference": "secret.py"}])
    assert any("cites a source that was not read" in p for p in _problems(state))


def test_unknown_label_is_reported():
    state = _state(components=[
        {"component_id": "C1", "name": "Model file", "claim_type": "guess", "evidence_ids": ["R1"]},
    ])
    assert any("invalid label 'guess'" in p for p in _problems(state))


def test_recommended_item_needs_no_source():
    state = _state(features=[
        {"feature_id": "F1", "name": "Add logging", "claim_type": "recommended", "evidence_ids": []},
    ])
    assert _problems(state) == []