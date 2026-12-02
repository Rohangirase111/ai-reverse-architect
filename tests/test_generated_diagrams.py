from backend.agents.generated_diagrams import generated_diagram_items, merge_generated_diagrams
from backend.agents.trace_diagrams import build_generated_sections

TRACE = [
    {"step": "start", "status": "started", "detail": "Analysis started."},
    {"step": "website_agent", "status": "done", "detail": "Read 1 page"},
    {"step": "repository_agent", "status": "done", "detail": "Read 3 file(s)"},
    {"step": "validator", "status": "passed", "detail": "12 checks, 0 problems"},
]
SQL = "CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(255));"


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


def test_all_three_kinds_are_made_when_trace_and_tables_exist():
    kinds = [item["kind"] for item in generated_diagram_items(_generated())]
    assert kinds == ["sequence", "state", "data_model"]


def test_no_table_means_no_data_model_item():
    kinds = [item["kind"] for item in generated_diagram_items(_generated(sql="print('hi')"))]
    assert kinds == ["sequence", "state"]


def test_items_say_they_are_not_the_model_guess():
    items = generated_diagram_items(_generated())
    assert all("not the model's guess" in item["note"] for item in items)


def test_merge_replaces_only_the_same_kind():
    payload = {
        "generated": _generated(),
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
    kinds = [item["kind"] for item in payload["diagrams"]["items"]]
    assert "tech_stack" in kinds
    assert all(item["mermaid"] != "model guess" for item in payload["diagrams"]["items"])
    assert kinds.count("sequence") == 1


def test_merge_creates_the_block_when_diagrams_did_not_run():
    payload = {"generated": _generated()}
    merge_generated_diagrams(payload)
    assert payload["diagrams"]["status"] == "not_run"
    assert len(payload["diagrams"]["items"]) == 3