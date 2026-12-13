"""Turns the data-built sections into diagram items that the report page and the Markdown report can draw.

Every item has a label, so the page never shows "Label missing":
- sequence, state, data model and agent flow come from the run trace or the code: "observed".
- the use case view comes from the users and journeys step, which is the model's reading: "inferred".
"""

import re

from backend.agents.system_flow_diagrams import system_flow_items

TRACE_NOTE = "drawn from the run trace, not the model's guess"
TABLE_NOTE = "drawn from CREATE TABLE statements in the files that were read, not the model's guess"
FLOW_NOTE = "the fixed pipeline in backend/agents/graph.py, drawn from the code, not the model's guess"
USE_CASE_NOTE = (
    "users and journeys found by the model from the sources. No lines are drawn, "
    "because the sources do not say which user does which journey"
)

AGENT_FLOW = """flowchart TD
  START(["Start"]) --> WEB["website_agent"]
  START --> REPO["repository_agent"]
  WEB --> GATE{"evidence_gate"}
  REPO --> GATE
  GATE -->|"no text read"| STOP(["Stop, no AI calls"])
  GATE -->|"text read"| ARCH["architecture_analyst"]
  ARCH --> JOUR["users_journeys_analyst"]
  JOUR --> SEC["security_reviewer"]
  SEC --> VAL["validator"]
  VAL -->|"problems and attempts below 2"| ARCH
  VAL -->|"otherwise"| SHOT["screenshot_reader, if screenshots"]
  SHOT --> DRAW["diagram_drafter"]
  DRAW --> DONE(["Finish"])
"""


def _text(value, limit=70):
    cleaned = " ".join(re.sub(r'["#;]', "'", str(value or "")).split())
    return cleaned[:limit] or "unnamed"


def generated_diagram_items(generated):
    """Returns one labelled item for each data-built diagram that exists. Returns nothing when the data is missing."""
    generated = generated or {}
    items = []
    sequence = (generated.get("sequence") or {}).get("mermaid")
    if sequence:
        items.append(
            {
                "kind": "sequence",
                "title": "How this analysis ran: sequence (AI Reverse Architect)",
                "mermaid": sequence,
                "note": TRACE_NOTE,
                "label": "observed",
            }
        )
    state = (generated.get("state") or {}).get("mermaid")
    if state:
        items.append(
            {
                "kind": "state",
                "title": "How this analysis ran: step status (AI Reverse Architect)",
                "mermaid": state,
                "note": TRACE_NOTE,
                "label": "observed",
            }
        )
    model = generated.get("data_model") or {}
    if model.get("found") and model.get("mermaid"):
        items.append(
            {
                "kind": "data_model",
                "title": "Database tables found in the files that were read",
                "mermaid": model["mermaid"],
                "note": TABLE_NOTE,
                "label": "observed",
            }
        )
    return items


def agent_flow_item():
    """The analysis pipeline, drawn from the fixed graph in the code."""
    return {
        "kind": "agent_flow",
        "title": "Agent flow of the analysis pipeline",
        "mermaid": AGENT_FLOW,
        "note": FLOW_NOTE,
        "label": "observed",
    }


def use_case_item(journeys):
    """Users as actor boxes outside a system boundary; journeys as use-case ovals inside it. No arrows are drawn."""
    items = [item for item in ((journeys or {}).get("items") or []) if isinstance(item, dict)]
    actors = [item for item in items if item.get("kind") == "user"]
    cases = [item for item in items if item.get("kind") == "journey"]
    if not actors and not cases:
        return None

    def name(item, limit):
        head = str(item.get("text") or "").split(":", 1)[0].strip()
        return _text(head, limit)

    lines = ["flowchart LR"]
    if actors:
        lines.append('  subgraph ACTORS["Users"]')
        lines.append("    direction TB")
        lines += [f'    U{n}["{name(item, 40)}"]' for n, item in enumerate(actors, start=1)]
        lines += [f"    U{n} ~~~ U{n + 1}" for n in range(1, len(actors))]
        lines.append("  end")
    if cases:
        lines.append('  subgraph SYSTEM["AI Reverse Architect"]')
        lines.append("    direction TB")
        lines += [f'    J{n}(["{name(item, 40)}"])' for n, item in enumerate(cases, start=1)]
        lines += [f"    J{n} ~~~ J{n + 1}" for n in range(1, len(cases))]
        lines.append("  end")
    if actors and cases:
        lines.append("  ACTORS ~~~ SYSTEM")
    return {
        "kind": "use_case",
        "title": "Use case view: users and journeys",
        "mermaid": "\n".join(lines),
        "note": USE_CASE_NOTE,
        "label": "inferred",
    }


def merge_generated_diagrams(payload):
    """Adds the new items to payload['diagrams']['items'].

    An older item is replaced only when a new item has the same kind.
    If the model drew a kind that the new items do not cover, the model's item is kept and its label still says it is inferred.
    """
    new_items = generated_diagram_items(payload.get("generated"))
    new_items.append(agent_flow_item())
    new_items.extend(system_flow_items(payload.get("system_flow")))
    use_case = use_case_item(payload.get("journeys"))
    if use_case:
        new_items.append(use_case)
    new_kinds = {item["kind"] for item in new_items}
    block = payload.get("diagrams")
    if not isinstance(block, dict):
        block = {"status": "not_run", "items": [], "problems": []}
    old_items = [item for item in (block.get("items") or []) if isinstance(item, dict)]
    kept = [item for item in old_items if item.get("kind") not in new_kinds]
    payload["diagrams"] = {**block, "items": kept + new_items}
    return payload
