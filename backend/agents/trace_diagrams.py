"""Builds report sections from real data: the run trace, the files that were read, and the dependency list.

Nothing here calls an AI model. If a fact is not in the input, the output says so instead of guessing.
"""

import re

NO_TRACE_MESSAGE = "The run trace is empty, so no sequence or state diagram was drawn."
NO_TABLE_MESSAGE = "No CREATE TABLE statement was found in the files that were read."
NO_ENDPOINT_MESSAGE = "No route decorator was found in the files that were read."

PARTICIPANT_NAMES = {
    "start": "Orchestrator",
    "website_agent": "Website reader",
    "repository_agent": "Repository reader",
    "evidence_gate": "Evidence gate",
    "architecture_analyst": "Architecture analyst",
    "users_journeys_analyst": "Journeys analyst",
    "system_flow_analyst": "Target system analyst",
    "security_reviewer": "Security reviewer",
    "validator": "Validator",
    "diagram_drafter": "Diagram drafter",
    "screenshot_reader": "Screenshot reader",
}

STACK_HINTS = {
    "fastapi": "FastAPI",
    "flask": "Flask",
    "django": "Django",
    "express": "Express",
    "langgraph": "LangGraph",
    "langchain": "LangChain",
    "google-genai": "Gemini API client",
    "openai": "OpenAI API client",
    "sqlalchemy": "SQLAlchemy",
    "psycopg": "PostgreSQL driver",
    "pandas": "pandas",
    "scikit-learn": "scikit-learn",
    "react": "React",
    "vite": "Vite",
    "pytest": "pytest",
}

_UNSAFE = re.compile(r'[;:#"<>{}\[\]\\]')
_NAME_CHARS = re.compile(r"\W")
_CREATE_TABLE = re.compile(r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`"\[]?(\w+)[`"\]]?\s*\(', re.IGNORECASE)
_FOREIGN_KEY = re.compile(r'FOREIGN\s+KEY\s*\(\s*[`"\[]?(\w+)[`"\]]?\s*\)\s*REFERENCES\s+[`"\[]?(\w+)', re.IGNORECASE)
_REFERENCES = re.compile(r'REFERENCES\s+[`"\[]?(\w+)', re.IGNORECASE)
_COLUMN = re.compile(r'[`"\[]?(\w+)[`"\]]?(?:\s+([A-Za-z_]\w*))?', re.IGNORECASE)
_ROUTE = re.compile(r"""@\s*[\w.]+\.(get|post|put|patch|delete)\(\s*["']([^"']*)["']""", re.IGNORECASE)
_ROUTER_PREFIX = re.compile(r"""APIRouter\(\s*prefix\s*=\s*["']([^"']*)["']""")
_BLOB_PATH = re.compile(r"/blob/[^/]+/(.+)$")
_FILE_HEADER = re.compile(r"^File ([^\s:(]+)")
_NOT_COLUMNS = {"PRIMARY", "FOREIGN", "UNIQUE", "CHECK", "CONSTRAINT", "KEY", "INDEX"}


def _clean(value, limit=70):
    """Removes characters that break Mermaid text and shortens long text."""
    text = " ".join(_UNSAFE.sub(" ", str(value or "")).split())
    if len(text) > limit:
        text = text[: limit - 3].rstrip() + "..."
    return text


def _collect_strings(value, out):
    if isinstance(value, str):
        out.append(value)
    elif isinstance(value, dict):
        for item in value.values():
            _collect_strings(item, out)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _collect_strings(item, out)
    return out


def _steps(trace):
    steps = []
    for item in trace or []:
        if not isinstance(item, dict):
            continue
        name = _NAME_CHARS.sub("_", str(item.get("step") or "step")).strip("_") or "step"
        steps.append(
            {
                "step": name,
                "status": _clean(item.get("status"), 30) or "unknown",
                "detail": _clean(item.get("detail")),
            }
        )
    return steps


def sequence_diagram(trace, run_status=None):
    """Mermaid sequence diagram drawn from the recorded steps, in the order they were recorded."""
    steps = _steps(trace)
    if not steps:
        return None
    ids = {}
    for item in steps:
        ids.setdefault(item["step"], f"P{len(ids) + 1}")
    hub = ids.get("start", next(iter(ids.values())))
    lines = ["sequenceDiagram", "    participant U as User"]
    for name, pid in ids.items():
        label = PARTICIPANT_NAMES.get(name, name.replace("_", " "))
        lines.append(f"    participant {pid} as {label}")
    lines.append(f"    U->>{hub}: Analysis submitted")
    for item in steps:
        if item["step"] == "start":
            continue
        pid = ids[item["step"]]
        lines.append(f"    {hub}->>{pid}: run")
        reply = item["status"] + (f": {item['detail']}" if item["detail"] else "")
        lines.append(f"    {pid}-->>{hub}: {reply}")
    lines.append(f"    {hub}-->>U: run {_clean(run_status or 'finished', 30)}")
    return "\n".join(lines)


def state_diagram(trace, run_status=None):
    """Mermaid state diagram: one state per recorded step, with the status it reported."""
    steps = _steps(trace)
    if not steps:
        return None
    lines = ["stateDiagram-v2"]
    previous = "[*]"
    for number, item in enumerate(steps, start=1):
        state_id = f"S{number}"
        lines.append(f'    state "{item["step"]} - {item["status"]}" as {state_id}')
        lines.append(f"    {previous} --> {state_id}")
        previous = state_id
    if run_status:
        lines.append(f'    state "run - {_clean(run_status, 30)}" as RUN')
        lines.append(f"    {previous} --> RUN")
        previous = "RUN"
    lines.append(f"    {previous} --> [*]")
    return "\n".join(lines)


def _table_body(text, open_index):
    depth = 0
    for index in range(open_index, len(text)):
        if text[index] == "(":
            depth += 1
        elif text[index] == ")":
            depth -= 1
            if depth == 0:
                return text[open_index + 1 : index]
    return None


def _split_top_level(body):
    parts, depth, current = [], 0, ""
    for char in body:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        if char == "," and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += char
    parts.append(current)
    return [part.strip() for part in parts if part.strip()]


def _add_relation(relations, parent, child, column):
    item = {"parent": parent, "child": child, "column": column}
    if item not in relations:
        relations.append(item)


def _parse_tables(texts):
    tables = {}
    relations = []
    for text in texts:
        for match in _CREATE_TABLE.finditer(text):
            name = match.group(1)
            if name in tables:
                continue
            body = _table_body(text, match.end() - 1)
            if body is None:
                continue
            columns = []
            for part in _split_top_level(body):
                head = part.split()[0].strip('`"[]').upper()
                if head in _NOT_COLUMNS:
                    fk = _FOREIGN_KEY.search(part)
                    if fk:
                        _add_relation(relations, fk.group(2), name, fk.group(1))
                    continue
                column = _COLUMN.match(part)
                if not column:
                    continue
                column_name = column.group(1)
                flags = []
                if "PRIMARY KEY" in part.upper():
                    flags.append("PK")
                ref = _REFERENCES.search(part)
                if ref:
                    flags.append("FK")
                    _add_relation(relations, ref.group(1), name, column_name)
                columns.append({"type": column.group(2) or "UNTYPED", "name": column_name, "flags": flags})
            tables[name] = columns
    return tables, relations


def data_model(texts):
    """Mermaid ER diagram from CREATE TABLE statements in the text that was read."""
    tables, relations = _parse_tables(texts)
    if not tables:
        return {"found": False, "message": NO_TABLE_MESSAGE, "tables": [], "relations": [], "mermaid": None}
    lines = ["erDiagram"]
    for name, columns in tables.items():
        if not columns:
            lines.append(f"    {name}")
            continue
        lines.append(f"    {name} {{")
        for column in columns:
            keys = f" {', '.join(column['flags'])}" if column["flags"] else ""
            lines.append(f"        {column['type']} {column['name']}{keys}")
        lines.append("    }")
    for rel in relations:
        lines.append(f"    {rel['parent']} ||--o{{ {rel['child']} : references")
    return {
        "found": True,
        "message": f"{len(tables)} table(s) found in the files that were read.",
        "tables": list(tables),
        "relations": relations,
        "mermaid": "\n".join(lines),
    }


def _item_text(item):
    return " ".join(_collect_strings(item, []))


def _item_path(item):
    """The repository path of one evidence item, from its GitHub link or its 'File ...' header."""
    match = _BLOB_PATH.search(str(item.get("source_reference") or ""))
    if match:
        return match.group(1)
    header = _FILE_HEADER.match(_item_text(item).strip())
    return header.group(1) if header else ""


def find_endpoints(evidence_items):
    """Route decorators in the evidence that was read. Each route gets the prefix of its own file's APIRouter."""
    by_file = {}
    for item in evidence_items or []:
        if isinstance(item, dict):
            by_file.setdefault(_item_path(item), []).append(_item_text(item))
    found = []
    for texts in by_file.values():
        prefix_match = _ROUTER_PREFIX.search(" ".join(texts))
        prefix = prefix_match.group(1).rstrip("/") if prefix_match else ""
        for text in texts:
            for match in _ROUTE.finditer(text):
                item = {"method": match.group(1).upper(), "path": f"{prefix}{match.group(2)}" or "/"}
                if item not in found:
                    found.append(item)
    return found


def _dependency_names(dependencies):
    names = []
    for item in dependencies or []:
        name = ""
        if isinstance(item, str):
            name = item
        elif isinstance(item, dict):
            for key in ("text", "name", "package", "dependency"):
                if isinstance(item.get(key), str):
                    name = item[key]
                    break
        name = re.split(r"[=<>!~\[ ;]", name.strip())[0].lower()
        if name:
            names.append(name)
    return names


def beginner_steps(dependencies, endpoints, tables):
    """A template build guide, filled from the detected stack. Check each step against the project."""
    names = _dependency_names(dependencies)
    stack = [label for key, label in STACK_HINTS.items() if key in names]
    stack_text = ", ".join(stack) if stack else "no known framework was found in the dependency list"
    dep_text = ", ".join(names) if names else "no dependency list was read"
    endpoint_text = (
        f"{len(endpoints)} route(s) found in the files that were read"
        if endpoints
        else "no route was found in the files that were read"
    )
    table_text = (
        ", ".join(tables)
        if tables
        else "no CREATE TABLE statement was found in the files that were read"
    )
    return [
        "Write the problem and the users in one paragraph. Name the inputs and the outputs.",
        f"Install the tools for the detected stack: {stack_text}.",
        "Create a project folder, a Python virtual environment and a Git repository. Add a .gitignore that excludes .env and the virtual environment.",
        f"List the dependencies in requirements.txt or package.json. Detected: {dep_text}.",
        "Store API keys and database URLs in environment variables. Never write them in the code.",
        f"Build the backend routes. Detected: {endpoint_text}.",
        f"Create the database tables. Detected: {table_text}.",
        "Write one function per workflow step. Keep each step small and return plain data.",
        "Connect the AI model through one provider function. Ask for JSON and check the JSON before using it.",
        "Build the frontend pages: an input form, a progress view and a report view.",
        "Write tests for the safety rules and the data checks, then run them.",
        "Run the backend and the frontend on your computer and test one full example.",
        "Deploy the backend and the frontend. Open the health address first and wait for it to respond.",
        "Record the results with screenshots, a test record and the known limits.",
    ]


def build_generated_sections(data):
    """Builds every section that must come from data. Input keys: status, trace, repository, website, dependencies."""
    trace = data.get("trace") or []
    run_status = data.get("status")
    repository = data.get("repository") or {}
    texts = _collect_strings([repository, data.get("website")], [])
    model = data_model(texts)
    endpoints = find_endpoints(repository.get("evidence") or [])
    sequence = sequence_diagram(trace, run_status)
    state = state_diagram(trace, run_status)
    return {
        "sequence": {
            "mermaid": sequence,
            "message": None if sequence else NO_TRACE_MESSAGE,
            "source": "Drawn from the run trace, not the model's guess. Steps are in the order they were recorded; the two readers ran in parallel.",
        },
        "state": {
            "mermaid": state,
            "message": None if state else NO_TRACE_MESSAGE,
            "source": "Drawn from the run trace. Each state is a recorded step and the status it reported.",
        },
        "data_model": model,
        "api_endpoints": {
            "items": endpoints,
            "message": None if endpoints else NO_ENDPOINT_MESSAGE,
            "note": "Taken from route decorators in the files that were read, with the prefix of each file's router. May be incomplete.",
        },
        "build_guide": {
            "steps": beginner_steps(data.get("dependencies") or [], endpoints, model["tables"]),
            "note": "Template built from the detected stack. Check each step against this project.",
        },
    }