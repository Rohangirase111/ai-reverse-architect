from backend.agents.graph import _build_payload
from backend.api.agent_routes import _add_generated_sections


def test_data_built_diagrams_reach_the_diagram_list_and_replace_model_guesses():
    final_state = {
        "trace": [
            {"step": "start", "status": "started", "detail": "Analysis started."},
            {"step": "repository_agent", "status": "done", "detail": "Read 1 file(s)"},
        ],
        "analysis": None,
        "validation": {"passed": False, "problems": ["example"]},
        "repository": {"evidence": [{"text": "CREATE TABLE users (id INTEGER PRIMARY KEY);"}]},
        "website": {},
    }
    payload = _build_payload("Test", final_state)
    payload["diagrams"] = {
        "status": "done",
        "problems": [],
        "items": [{"kind": "sequence", "title": "model", "mermaid": "model guess", "note": "x"}],
    }
    _add_generated_sections(payload)
    items = payload["diagrams"]["items"]
    kinds = [item["kind"] for item in items]
    assert "sequence" in kinds
    assert "state" in kinds
    assert "data_model" in kinds
    assert all(item["mermaid"] != "model guess" for item in items)
    assert "generated" in payload