from backend.agents.generated_diagrams import (
    agent_flow_item,
    generated_diagram_items,
    merge_generated_diagrams,
    use_case_item,
)
from backend.agents.trace_diagrams import build_generated_sections

TRACE = [
    {"step": "start", "status": "started", "detail": "Analysis started."},
    {"step": "website_agent", "status": "done", "detail": "Read 1 page"},
    {"step": "repository_agent", "status": "done", "detail": "Read 3 file(s)"},
    {"step": "validator", "status": "passed", "detail": "12 checks, 0 problems"},
]
SQL = "CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(255));"
JOURNEYS = {
    "items": [
        {"kind": "user", "text": "Student: a college user", "label": "observed", "source": "README.md"},
        {"kind": "journey", "text": "Perform multi-agent analysis", "label": "inferred", "source": "README.md"},
        {"kind": "business_rule", "text": "Each account can start 5 runs", "label": "observed", "source": "README.md"},
    ]
}


def _generated(sql=SQL):
    return build_generated_sections(
        {
            "status": "complete",
            "trace": TRACE,
            "repository": {"evidence": [{"text": sql}]},
            "website": {},
            "dependencies": [],
        }
    )


def test_all_three_data_kinds_are_made_and_every_one_has_a_label():
    items = generated_diagram_items(_generated())
    assert [item["kind"] for item in items] == ["sequence", "state", "data_model"]
    assert all(item["label"] == "observed" for item in items)


def test_no_table_means_no_data_model_item():
    kinds = [item["kind"] for item in generated_diagram_items(_generated(sql="print('hi')"))]
    assert kinds == ["sequence", "state"]


def test_items_say_they_are_not_the_model_guess():
    items = generated_diagram_items(_generated())
    assert all("not the model's guess" in item["note"] for item in items)


def test_agent_flow_item_is_labelled_and_names_the_agents():
    item = agent_flow_item()
    assert item["kind"] == "agent_flow"
    assert item["label"] == "observed"
    for name in ("website_agent", "repository_agent", "evidence_gate", "validator"):
        assert name in item["mermaid"]


def test_use_case_item_has_no_arrows_and_is_inferred():
    item = use_case_item(JOURNEYS)
    assert item["kind"] == "use_case"
    assert item["label"] == "inferred"
    assert "-->" not in item["mermaid"]
    assert "Student" in item["mermaid"]
    assert "Perform multi-agent analysis" in item["mermaid"]


def test_use_case_item_is_none_without_users_or_journeys():
    assert use_case_item(None) is None
    assert use_case_item({"items": []}) is None


def test_merge_replaces_only_the_same_kind():
    payload = {
        "generated": _generated(),
        "journeys": JOURNEYS,
        "diagrams": {
            "status": "done",
            "problems": [],
            "items": [
                {"kind": "sequence", "title": "old", "mermaid": "model guess", "note": "x"},
                {"kind": "tech_stack", "title": "stack", "mermaid": "flowchart LR", "note": "x"},
            ],
        },
    }
    merge_generated_diagrams(payload)
    items = payload["diagrams"]["items"]
    kinds = [item["kind"] for item in items]
    assert "tech_stack" in kinds
    assert all(item["mermaid"] != "model guess" for item in items)
    assert kinds.count("sequence") == 1
    assert "agent_flow" in kinds
    assert "use_case" in kinds


def test_merge_creates_the_block_when_diagrams_did_not_run():
    payload = {"generated": _generated(), "journeys": JOURNEYS}
    merge_generated_diagrams(payload)
    assert payload["diagrams"]["status"] == "not_run"
    assert len(payload["diagrams"]["items"]) == 5