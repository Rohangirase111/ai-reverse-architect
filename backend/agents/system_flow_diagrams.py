"""Draws the target system's sequence, state and data-flow diagrams from the checked data of system_flow_agent.
Names and labels are cleaned first, so the Mermaid text stays valid. Nothing here calls an AI model.
"""
import re

TARGET_NOTE = (
    "inferred by the model from the files and README that were read. Each step cites its source. "
    "This is not a live trace of the system, so a person must check it"
)
_UNSAFE = re.compile(r'[;:#"<>{}\[\]\\|()`]')


def _label(value, limit=60):
    text = " ".join(_UNSAFE.sub(" ", str(value or "")).split())
    if len(text) > limit:
        text = text[: limit - 3].rstrip() + "..."
    return text or "unnamed"


def _key(value):
    return _label(value).lower()


def _items(flow, key):
    return [item for item in (flow.get(key) or []) if isinstance(item, dict)]


def _part_ids(flow):
    """Gives each part a short id (P1, P2 and so on) so the diagram text stays simple."""
    ids = {}
    for part in _items(flow, "actors"):
        key = _key(part.get("name"))
        if key not in ids:
            ids[key] = (f"P{len(ids) + 1}", _label(part.get("name")))
    return ids


def sequence_mermaid(flow):
    ids = _part_ids(flow)
    lines = []
    for message in _items(flow, "sequence"):
        sender = ids.get(_key(message.get("from")))
        receiver = ids.get(_key(message.get("to")))
        if sender and receiver:
            lines.append(f"  {sender[0]}->>{receiver[0]}: {_label(message.get('message'), 70)}")
    if not lines:
        return None
    header = [f"  participant {part_id} as {name}" for part_id, name in ids.values()]
    return "\n".join(["sequenceDiagram"] + header + lines)


def state_mermaid(flow):
    names = {}
    edges = []
    for change in _items(flow, "states"):
        pair = []
        for field in ("from", "to"):
            display = _label(change.get(field))
            key = display.lower()
            if key not in names:
                names[key] = (f"S{len(names) + 1}", display)
            pair.append(names[key][0])
        event = _label(change.get("event"), 50) if change.get("event") else ""
        edges.append(f"  {pair[0]} --> {pair[1]}" + (f": {event}" if event else ""))
    if not edges:
        return None
    header = [f'  state "{display}" as {state_id}' for state_id, display in names.values()]
    return "\n".join(["stateDiagram-v2"] + header + edges)


def dataflow_mermaid(flow):
    ids = _part_ids(flow)
    edges = []
    for item in _items(flow, "data_flows"):
        sender = ids.get(_key(item.get("from")))
        receiver = ids.get(_key(item.get("to")))
        if sender and receiver:
            data = _label(item.get("data"), 50) if item.get("data") else "data"
            edges.append(f'  {sender[0]} -->|"{data}"| {receiver[0]}')
    if not edges:
        return None
    nodes = [f'  {part_id}["{name}"]' for part_id, name in ids.values()]
    return "\n".join(["flowchart LR"] + nodes + edges)


def system_flow_items(flow):
    """Returns one labelled item for each target diagram that has data. A failed or missing step draws nothing."""
    if not isinstance(flow, dict) or flow.get("status") != "done":
        return []
    builders = [
        ("target_sequence", "Target system: messages between its parts (sequence)", sequence_mermaid),
        ("target_state", "Target system: how a record or request changes state", state_mermaid),
        ("target_dataflow", "Target system: data moving between its parts", dataflow_mermaid),
    ]
    items = []
    for kind, title, build in builders:
        code = build(flow)
        if code:
            items.append({"kind": kind, "title": title, "mermaid": code, "note": TARGET_NOTE, "label": "inferred"})
    return items