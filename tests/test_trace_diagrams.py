from backend.agents.graph import _build_payload
from backend.agents.trace_diagrams import (
    NO_TABLE_MESSAGE,
    build_generated_sections,
    data_model,
    find_endpoints,
    sequence_diagram,
    state_diagram,
)

TRACE = [
    {"step": "start", "status": "started", "detail": "Analysis started."},
    {"step": "website_agent", "status": "done", "detail": "Read 1 page: https://example.com"},
    {"step": "repository_agent", "status": "done", "detail": "Read 3 file(s)"},
    {"step": "validator", "status": "passed", "detail": "12 checks: 0 problems; see: note"},
]


def test_sequence_diagram_lists_participants_and_removes_unsafe_characters():
    text = sequence_diagram(TRACE, "complete")
    assert text.startswith("sequenceDiagram")
    assert text.count("participant ") == 5
    assert "P4-->>P1: passed: 12 checks 0 problems see note" in text
    assert "see: note" not in text


def test_state_diagram_chains_the_steps_in_order():
    text = state_diagram(TRACE, "complete")
    assert text.startswith("stateDiagram-v2")
    assert '"website_agent - done"' in text
    assert "[*] --> S1" in text
    assert "S4 --> RUN" in text
    assert "RUN --> [*]" in text


def test_empty_trace_draws_nothing():
    assert sequence_diagram([]) is None
    assert state_diagram([]) is None


def test_data_model_reads_tables_columns_and_foreign_keys():
    sql = """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        email VARCHAR(255) NOT NULL UNIQUE
    );
    CREATE TABLE sessions (
        token TEXT PRIMARY KEY,
        user_id INTEGER REFERENCES users(id),
        expires_at TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """
    result = data_model([sql])
    assert result["found"] is True
    assert result["tables"] == ["users", "sessions"]
    assert "users ||--o{ sessions : references" in result["mermaid"]
    assert result["mermaid"].count("||--o{") == 1
    assert "VARCHAR email" in result["mermaid"]


def test_no_create_table_says_so_and_draws_nothing():
    result = data_model(["print('hello')"])
    assert result["found"] is False
    assert result["message"] == NO_TABLE_MESSAGE
    assert result["mermaid"] is None


def test_endpoints_come_from_route_decorators():
    code = """
@router.post("/api/v1/agent-analyses/form")
def create():
    pass

@app.get('/health')
def health():
    pass
"""
    items = find_endpoints([code])
    assert {"method": "POST", "path": "/api/v1/agent-analyses/form"} in items
    assert {"method": "GET", "path": "/health"} in items


def test_generated_sections_use_repository_text_and_dependencies():
    data = {
        "status": "complete",
        "trace": TRACE,
        "repository": {"evidence": [{"text": "CREATE TABLE users (id INTEGER PRIMARY KEY);"}]},
        "website": {},
        "dependencies": [{"name": "fastapi"}],
    }
    sections = build_generated_sections(data)
    assert sections["sequence"]["mermaid"].startswith("sequenceDiagram")
    assert sections["state"]["mermaid"].startswith("stateDiagram-v2")
    assert sections["data_model"]["tables"] == ["users"]
    assert any("FastAPI" in step for step in sections["build_guide"]["steps"])


def test_payload_contains_generated_sections():
    final_state = {
        "trace": TRACE,
        "analysis": {"title": "Example"},
        "validation": {"passed": True, "problems": []},
        "repository": {},
        "website": {},
    }
    payload = _build_payload("Test", final_state)
    assert payload["status"] == "complete"
    assert payload["generated"]["sequence"]["mermaid"].startswith("sequenceDiagram")