"""Turns the data-built sections into diagram items that the report page and the Markdown report already draw.

The page draws any item in result.diagrams.items whose kind is sequence, state or data_model.
These items come from the run trace and from CREATE TABLE statements in the files that were read,
not from the model's guess.
"""

TRACE_NOTE = "drawn from the run trace, not the model's guess"
TABLE_NOTE = "drawn from CREATE TABLE statements in the files that were read, not the model's guess"


def generated_diagram_items(generated: dict) -> list[dict]:
    """Returns one item for each data-built diagram that exists. Returns nothing when the data is missing."""
    generated = generated or {}
    items = []
    sequence = (generated.get("sequence") or {}).get("mermaid")
    if sequence:
        items.append(
            {
                "kind": "sequence",
                "title": "Sequence diagram of this run",
                "mermaid": sequence,
                "note": TRACE_NOTE,
            }
        )
    state = (generated.get("state") or {}).get("mermaid")
    if state:
        items.append(
            {
                "kind": "state",
                "title": "Step status diagram of this run",
                "mermaid": state,
                "note": TRACE_NOTE,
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
            }
        )
    return items


def merge_generated_diagrams(payload: dict) -> dict:
    """Adds the generated items to payload['diagrams']['items'].

    An older item is replaced only when a generated item has the same kind.
    If the model drew a kind that the data did not find, the model's item is kept and its label still says it is inferred.
    """
    new_items = generated_diagram_items(payload.get("generated") or {})
    new_kinds = {item["kind"] for item in new_items}
    block = payload.get("diagrams")
    if not isinstance(block, dict):
        block = {"status": "not_run", "items": [], "problems": []}
    old_items = [item for item in (block.get("items") or []) if isinstance(item, dict)]
    kept = [item for item in old_items if item.get("kind") not in new_kinds]
    payload["diagrams"] = {**block, "items": kept + new_items}
    return payload