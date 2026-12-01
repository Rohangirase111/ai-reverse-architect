"""Security concerns should cite a readable reference, and the validator should accept it.

These tests use fake replies and never call Gemini.
"""

from backend.agents import security_agent, validator_agent
from backend.agents.state import SECURITY_LABEL

REFERENCE = "https://github.com/x/y/blob/main/model.pkl"


def make_state():
    evidence = [
        {
            "evidence_id": "ev_repo_1",
            "source_type": "repository",
            "description": "Saved model file.",
            "source_reference": REFERENCE,
        }
    ]
    return {
        "app_name": "Loan App",
        "description": "",
        "website": {"status": "skipped", "evidence": []},
        "repository": {
            "status": "done",
            "files": ["model.pkl"],
            "evidence": evidence,
            "source_url": "https://github.com/x/y",
        },
        "analysis": {"summary": "A loan prediction project."},
        "security": None,
        "validation": None,
        "attempts": 1,
        "trace": [],
    }


def test_security_concern_cites_reference_instead_of_internal_id(monkeypatch):
    fake_reply = {
        "concerns": [
            {
                "title": "Saved model file",
                "source": "ev_repo_1",
                "why_it_matters": "A saved model file may need checking.",
                "beginner_action": "Check where the file is loaded.",
            }
        ],
        "edge_cases": [],
    }
    monkeypatch.setattr(security_agent, "ask_model_json", lambda prompt: fake_reply)

    result = security_agent.security_agent(make_state())
    concern = result["security"]["concerns"][0]

    assert concern["source"] == REFERENCE
    assert concern["label"] == SECURITY_LABEL


def test_validator_accepts_the_readable_reference():
    state = make_state()
    state["security"] = {
        "status": "done",
        "concerns": [
            {
                "title": "Saved model file",
                "source": REFERENCE,
                "why_it_matters": "A saved model file may need checking.",
                "beginner_action": "Check where the file is loaded.",
                "label": SECURITY_LABEL,
            }
        ],
        "edge_cases": [],
    }

    problems = validator_agent.validator_agent(state)["validation"]["problems"]

    assert not any("cites a source" in problem for problem in problems), problems


def test_validator_still_rejects_an_unknown_source():
    state = make_state()
    state["security"] = {
        "status": "done",
        "concerns": [
            {
                "title": "Made up",
                "source": "https://example.org/unknown",
                "why_it_matters": "Not from the evidence.",
                "beginner_action": "Ignore.",
                "label": SECURITY_LABEL,
            }
        ],
        "edge_cases": [],
    }

    problems = validator_agent.validator_agent(state)["validation"]["problems"]

    assert any("cites a source" in problem for problem in problems)