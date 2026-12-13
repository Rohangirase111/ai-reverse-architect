from backend.agents import system_flow_agent as flow_module
from backend.agents.generated_diagrams import merge_generated_diagrams
from backend.agents.graph import SYSTEM_FLOW_NODE, build_agent_graph
from backend.agents.system_flow_agent import system_flow_agent
from backend.agents.system_flow_diagrams import sequence_mermaid, system_flow_items


def _use_fake_model(monkeypatch, reply, text="[source: README.md] The web page calls the API."):
    calls = []

    def fake_ask(prompt):
        calls.append(prompt)
        return reply

    monkeypatch.setattr(flow_module, "_source_text", lambda state: text)
    monkeypatch.setattr(flow_module, "all_known_sources", lambda state: ["README.md"])
    monkeypatch.setattr(flow_module, "source_names", lambda state: {})
    monkeypatch.setattr(flow_module, "ask_model_json", fake_ask)
    return calls


def test_items_without_a_source_or_unknown_part_are_dropped(monkeypatch):
    reply = {
        "parts": [
            {"name": "Web page", "source": "README.md", "claim_type": "observed"},
            {"name": "API", "source": "README.md", "claim_type": "inferred"},
            {"name": "Ghost", "source": "not-read.txt", "claim_type": "inferred"},
        ],
        "messages": [
            {"from": "Web page", "to": "API", "message": "submit form", "source": "README.md", "claim_type": "inferred"},
            {"from": "Web page", "to": "Nobody", "message": "send", "source": "README.md", "claim_type": "inferred"},
        ],
        "state_changes": [
            {"from": "pending", "to": "approved", "event": "review", "source": "README.md", "claim_type": "bogus"},
        ],
        "data_flows": [],
    }
    _use_fake_model(monkeypatch, reply)
    flow = system_flow_agent({"trace": []})["system_flow"]
    assert [part["name"] for part in flow["actors"]] == ["Web page", "API"]
    assert len(flow["sequence"]) == 1
    assert flow["states"][0]["label"] == "unknown"
    assert flow["dropped"] == 2


def test_no_source_text_skips_the_model(monkeypatch):
    calls = _use_fake_model(monkeypatch, {}, text="")
    update = system_flow_agent({"trace": []})
    assert calls == []
    assert update["system_flow"]["actors"] == []
    assert update["trace"][0]["status"] == "done"


def test_target_diagrams_are_labelled_inferred_and_use_part_names():
    flow = {
        "status": "done",
        "actors": [{"name": "Web page"}, {"name": "API"}],
        "sequence": [{"from": "Web page", "to": "API", "message": "submit form"}],
        "states": [{"from": "pending", "to": "approved", "event": "review"}],
        "data_flows": [{"from": "Web page", "to": "API", "data": "form data"}],
    }
    items = system_flow_items(flow)
    assert [item["kind"] for item in items] == ["target_sequence", "target_state", "target_dataflow"]
    assert all(item["label"] == "inferred" for item in items)
    assert "P1->>P2: submit form" in sequence_mermaid(flow)
    assert items[0]["mermaid"].startswith("sequenceDiagram")
    assert items[1]["mermaid"].startswith("stateDiagram-v2")
    assert items[2]["mermaid"].startswith("flowchart LR")


def test_failed_or_missing_flow_draws_nothing():
    assert system_flow_items({"status": "failed", "reason": "timeout"}) == []
    assert system_flow_items(None) == []


def test_merge_adds_target_items_and_keeps_model_items():
    flow = {
        "status": "done",
        "actors": [{"name": "API"}],
        "sequence": [{"from": "API", "to": "API", "message": "check"}],
        "states": [],
        "data_flows": [],
    }
    payload = {
        "generated": {},
        "journeys": {},
        "system_flow": flow,
        "diagrams": {
            "status": "done",
            "items": [{"kind": "other", "title": "t", "mermaid": "flowchart LR\n  A-->B", "note": "n", "label": "inferred"}],
            "problems": [],
        },
    }
    kinds = [item["kind"] for item in merge_generated_diagrams(payload)["diagrams"]["items"]]
    assert "other" in kinds
    assert "target_sequence" in kinds


def test_graph_has_the_system_flow_step():
    graph = build_agent_graph()
    assert SYSTEM_FLOW_NODE in graph.get_graph().nodes