"""Tests for the evidence gate and empty runs. Offline: no Gemini, website or GitHub calls."""

from backend.agents.graph import run_agent_analysis
from backend.agents.validator_agent import validator_agent
from backend.schemas.agent import AgentAnalysisRequest


def failing_website(state):
    return {
        "website": {
            "status": "failed",
            "reason": "robots.txt could not be checked, so the page was not read.",
            "source_url": "https://example.com",
        },
        "trace": [{"step": "website_agent", "status": "failed", "detail": "robots.txt could not be checked"}],
    }


def skipped_repository(state):
    return {
        "repository": {
            "status": "skipped",
            "reason": "No repository URL was given.",
            "source_url": None,
            "evidence": [],
        },
        "trace": [{"step": "repository_agent", "status": "skipped", "detail": "No repository URL was given."}],
    }


def working_website(state):
    return {
        "website": {
            "status": "done",
            "source_url": "https://example.com",
            "evidence": [
                {
                    "evidence_id": "ev_website_1",
                    "source_type": "website",
                    "description": "Visible text: Hi",
                    "source_reference": "https://example.com",
                }
            ],
            "overview": "A short page.",
            "items": [],
        },
        "trace": [{"step": "website_agent", "status": "done", "detail": "read page"}],
    }


def make_counting_nodes(calls: list) -> dict:
    def architecture(state):
        calls.append("architecture")
        return {
            "analysis": {
                "app_name": state["app_name"],
                "summary": "A summary.",
                "features": [],
                "status": "ok",
                "note": "",
                "application_model": None,
            },
            "trace": [{"step": "architecture_analyst", "status": "done", "detail": "analysed"}],
        }

    def security(state):
        calls.append("security")
        return {
            "security": {"status": "done", "disclaimer": "Not a penetration test.", "concerns": [], "edge_cases": []},
            "trace": [{"step": "security_reviewer", "status": "done", "detail": "reviewed"}],
        }

    return {
        "architecture_analyst": architecture,
        "security_reviewer": security,
        "validator": validator_agent,
    }


def test_no_evidence_stops_before_any_ai_step():
    calls: list = []
    nodes = {"website_agent": failing_website, "repository_agent": skipped_repository, **make_counting_nodes(calls)}
    payload = run_agent_analysis(
        AgentAnalysisRequest(app_name="Shop", website_url="https://example.com"), nodes=nodes
    )
    assert calls == []
    assert payload["status"] == "insufficient_evidence"
    assert payload["analysis"] is None
    assert payload["validation"]["passed"] is False
    assert any("robots.txt" in problem for problem in payload["validation"]["problems"])
    assert any(item["step"] == "evidence_gate" and item["status"] == "stopped" for item in payload["trace"])


def test_evidence_lets_the_analysis_run():
    calls: list = []
    nodes = {"website_agent": working_website, "repository_agent": skipped_repository, **make_counting_nodes(calls)}
    payload = run_agent_analysis(
        AgentAnalysisRequest(app_name="Shop", website_url="https://example.com"), nodes=nodes
    )
    assert "architecture" in calls
    assert payload["status"] in ("complete", "complete_with_problems")
    assert any(item["step"] == "evidence_gate" and item["status"] == "passed" for item in payload["trace"])


def test_validator_flags_a_run_with_nothing_read():
    result = validator_agent(
        {
            "website": {"status": "failed"},
            "repository": {"status": "skipped"},
            "security": {},
            "analysis": {"summary": "x"},
        }
    )
    assert result["validation"]["passed"] is False
    assert any("No website or repository text was read" in problem for problem in result["validation"]["problems"])