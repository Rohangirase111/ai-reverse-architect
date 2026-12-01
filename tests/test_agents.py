"""Offline tests for the agent workflow. No Gemini, website or GitHub calls are made."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.api import agent_routes
from backend.agents.common import AgentStepError, parse_json_object
from backend.agents.graph import build_agent_graph
from backend.agents.security_agent import finalize_items
from backend.agents.state import SECURITY_LABEL
from backend.agents.validator_agent import validator_agent
from backend.agents.website_agent import website_agent
from backend.main import app
from backend.schemas.agent import AgentAnalysisRequest

WEB_EVIDENCE = {
    "evidence_id": "ev_website_1",
    "source_type": "website",
    "description": "Page title: Shop\nVisible text: Buy now",
    "source_reference": "https://shop.example",
}


def make_nodes(architecture_calls: list, guide_path: str = "app/main.py") -> dict:
    """Fake agents that return fixed answers. Only the validator is real."""

    def website(state):
        return {
            "website": {
                "status": "done",
                "source_url": "https://shop.example",
                "evidence": [WEB_EVIDENCE],
                "overview": "A shop page.",
                "items": [{"claim": "A Buy now button is shown.", "label": "observed", "source": "ev_website_1"}],
            },
            "trace": [{"step": "website_agent", "status": "done", "detail": "read page"}],
        }

    def repository(state):
        return {
            "repository": {
                "status": "done",
                "source_url": "https://github.com/example/shop",
                "files": ["app/main.py"],
                "evidence": [],
                "overview": "A small app.",
                "reading_order": ["app/main.py"],
                "file_guide": [{"path": guide_path, "explanation": "Starts the app.", "label": "observed"}],
                "flow": [{"step": "Start", "files": ["app/main.py"]}],
                "glossary": [{"term": "API", "meaning": "A way for programs to talk."}],
                "beginner_checklist": ["Open app/main.py first."],
            },
            "trace": [{"step": "repository_agent", "status": "done", "detail": "read files"}],
        }

    def architecture(state):
        architecture_calls.append(list((state.get("validation") or {}).get("problems", [])))
        return {
            "analysis": {
                "app_name": state["app_name"],
                "summary": "A small app.",
                "features": [],
                "status": "ok",
                "note": "",
                "application_model": None,
            },
            "trace": [{"step": "architecture_analyst", "status": "done", "detail": "analysed"}],
        }

    def security(state):
        return {
            "security": {
                "status": "done",
                "disclaimer": "Not a penetration test.",
                "concerns": [
                    {
                        "title": "No input check seen",
                        "source": "app/main.py",
                        "label": SECURITY_LABEL,
                        "why_it_matters": "Could allow bad input.",
                        "beginner_action": "Look for input checks.",
                    }
                ],
                "edge_cases": [],
            },
            "trace": [{"step": "security_reviewer", "status": "done", "detail": "reviewed"}],
        }

    return {
        "website_agent": website,
        "repository_agent": repository,
        "architecture_analyst": architecture,
        "security_reviewer": security,
        "validator": validator_agent,
    }


def run_graph(nodes: dict, **changes) -> dict:
    state = {
        "app_name": "Shop",
        "description": "A shop website used for testing the agents.",
        "website_url": "https://shop.example",
        "repo_url": "https://github.com/example/shop",
        "attempts": 0,
        "trace": [],
    }
    state.update(changes)
    return build_agent_graph(nodes).invoke(state)


def test_good_run_passes_without_retry():
    calls: list = []
    final = run_graph(make_nodes(calls))
    assert len(calls) == 1
    assert final["validation"]["passed"] is True
    assert final["validation"]["problems"] == []
    steps = [item["step"] for item in final["trace"]]
    assert "website_agent" in steps
    assert "repository_agent" in steps
    assert "validator" in steps


def test_bad_file_path_triggers_one_retry_and_stays_flagged():
    calls: list = []
    final = run_graph(make_nodes(calls, guide_path="ghost/missing.py"))
    assert len(calls) == 2
    assert final["attempts"] == 2
    assert final["validation"]["passed"] is False
    assert any("ghost/missing.py" in problem for problem in final["validation"]["problems"])
    assert any("ghost/missing.py" in problem for problem in calls[1])


def test_skipped_website_branch_is_recorded():
    result = website_agent({"website_url": None, "trace": []})
    assert result["website"]["status"] == "skipped"
    assert result["trace"][0]["status"] == "skipped"


def test_validator_rejects_confirmed_vulnerability_wording():
    state = {
        "analysis": {"summary": "Shop app."},
        "website": {"items": []},
        "repository": {"files": ["a.py"]},
        "security": {"concerns": [{"title": "We found a vulnerability in login.", "source": "a.py", "label": SECURITY_LABEL}]},
    }
    result = validator_agent(state)
    assert result["validation"]["passed"] is False
    assert any("Forbidden" in problem for problem in result["validation"]["problems"])


def test_validator_rejects_invalid_label_and_unknown_source():
    state = {
        "analysis": {"summary": "Shop app."},
        "website": {
            "source_url": "https://shop.example",
            "evidence": [WEB_EVIDENCE],
            "items": [{"claim": "Guess.", "label": "guess", "source": "ev_website_9"}],
        },
        "repository": {},
        "security": {},
    }
    result = validator_agent(state)
    assert result["validation"]["passed"] is False
    assert len(result["validation"]["problems"]) >= 2


def test_validator_reports_missing_analysis():
    result = validator_agent({"website": {}, "repository": {}, "security": {}})
    assert any("Architecture analysis is missing" in problem for problem in result["validation"]["problems"])


def test_parse_json_object_accepts_code_fence():
    assert parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}


def test_parse_json_object_rejects_non_object():
    with pytest.raises(AgentStepError):
        parse_json_object("[1, 2]")


def test_security_label_cannot_be_overridden_by_model():
    items = finalize_items(
        [
            {
                "title": "x",
                "source": "a.py",
                "label": "confirmed vulnerability",
                "why_it_matters": "y",
                "beginner_action": "z",
            },
            "not a dict",
        ],
        ("title", "source", "why_it_matters", "beginner_action"),
    )
    assert len(items) == 1
    assert items[0]["label"] == SECURITY_LABEL


def test_request_needs_website_or_repository():
    with pytest.raises(ValidationError):
        AgentAnalysisRequest(app_name="Shop")


def test_request_accepts_website_only():
    request = AgentAnalysisRequest(app_name="Shop", website_url="https://shop.example")
    assert request.repo_url is None


# ---- Route tests: login is required. Fake session lookup, so the real database is not touched. ----

GOOD_HEADERS = {"Authorization": "Bearer good-token"}
ANALYSIS_BODY = {"app_name": "Shop", "website_url": "https://shop.example"}


def fake_session_user_id(token: str, db_path=None):
    return 7 if token == "good-token" else None


def test_route_requires_login(monkeypatch):
    monkeypatch.setattr(agent_routes, "session_user_id", fake_session_user_id)
    monkeypatch.setattr(agent_routes, "run_agent_analysis", lambda request, nodes=None: pytest.fail("agents must not run"))
    client = TestClient(app)
    response = client.post("/api/v1/agent-analyses", json=ANALYSIS_BODY)
    assert response.status_code == 401


def test_route_rejects_unknown_token(monkeypatch):
    monkeypatch.setattr(agent_routes, "session_user_id", fake_session_user_id)
    monkeypatch.setattr(agent_routes, "run_agent_analysis", lambda request, nodes=None: pytest.fail("agents must not run"))
    client = TestClient(app)
    response = client.post(
        "/api/v1/agent-analyses",
        json=ANALYSIS_BODY,
        headers={"Authorization": "Bearer wrong-token"},
    )
    assert response.status_code == 401


def test_route_rejects_request_without_source(monkeypatch):
    monkeypatch.setattr(agent_routes, "session_user_id", fake_session_user_id)
    client = TestClient(app)
    response = client.post("/api/v1/agent-analyses", json={"app_name": "Shop"}, headers=GOOD_HEADERS)
    assert response.status_code == 422


def test_route_returns_payload_from_agent_run(monkeypatch):
    monkeypatch.setattr(agent_routes, "session_user_id", fake_session_user_id)

    def fake_run(request, nodes=None):
        return {
            "app_name": "Shop",
            "status": "complete",
            "provider": {"name": "gemini", "model": "gemini-3.5-flash-lite"},
            "trace": [],
            "website": None,
            "repository": None,
            "analysis": None,
            "security": None,
            "validation": {"passed": True, "problems": []},
        }

    monkeypatch.setattr(agent_routes, "run_agent_analysis", fake_run)
    client = TestClient(app)
    response = client.post("/api/v1/agent-analyses", json=ANALYSIS_BODY, headers=GOOD_HEADERS)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "complete"
    assert [step["step"] for step in body["trace"]] == ["diagram_drafter"]