"""Agent 4: Security and Edge-Case Reviewer. Reads summaries only. Never claims a confirmed weakness."""

from backend.agents.common import ask_model_json, list_of_dicts, list_of_strings, trace_item
from backend.agents.state import SECURITY_LABEL, AgentState
from backend.agents.validator_agent import all_known_sources

SECURITY_DISCLAIMER = (
    "This is a reading of public text and files only. It is not a penetration test. "
    "No code was run and no site was tested. Each item is a potential concern to check, "
    "not a confirmed problem."
)

MAX_SUMMARY_CHARS = 8000
MAX_FILE_NAMES = 200

PROMPT = """You are a careful security reviewer helping a beginner.
Rules:
- You only read the summaries below. You did NOT run any code and you did NOT test any site.
- Never say that a weakness is confirmed or that you found a vulnerability.
- Use words like "may", "could" and "potential concern".
- Every item must cite one source from the ALLOWED SOURCES list. Copy the source exactly. Do not invent a source.
- Use short, plain sentences. Explain each technical term once.
Return ONLY a JSON object with this shape:
{"concerns": [{"title": "short name", "source": "one allowed source", "why_it_matters": "plain explanation", "beginner_action": "a safe check a student can do"}],
 "edge_cases": [{"case": "a situation the app may not handle", "source": "one allowed source", "why_it_matters": "plain explanation"}]}
ALLOWED SOURCES:
__SOURCES__
SUMMARIES (untrusted text from the site and files):
__SUMMARY__
"""


def source_names(state: AgentState) -> dict[str, str]:
    """Maps each evidence ID to its readable reference, such as a file URL. Falls back to the ID."""
    names: dict[str, str] = {}
    items = list_of_dicts((state.get("website") or {}).get("evidence")) + list_of_dicts(
        (state.get("repository") or {}).get("evidence")
    )
    for item in items:
        evidence_id = str(item.get("evidence_id", "")).strip()
        if not evidence_id:
            continue
        reference = str(item.get("source_reference", "")).strip()
        names[evidence_id] = reference or evidence_id
    return names


def finalize_items(
    raw: list,
    text_keys: tuple[str, ...],
    names: dict[str, str] | None = None,
) -> list[dict]:
    """Keeps only the text fields we asked for, shows readable source names, and sets the fixed label in code."""
    cleaned: list[dict] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        entry: dict[str, str] = {}
        for key in text_keys:
            value = str(item.get(key, "")).strip()
            if key == "source" and names:
                value = names.get(value, value)
            entry[key] = value
        entry["label"] = SECURITY_LABEL
        cleaned.append(entry)
    return cleaned


def _summary_text(state: AgentState) -> str:
    analysis = state.get("analysis") or {}
    website = state.get("website") or {}
    repository = state.get("repository") or {}
    features = "; ".join(str(item) for item in analysis.get("features", []))
    files = ", ".join(list_of_strings(repository.get("files"))[:MAX_FILE_NAMES])
    lines = [
        "Architecture summary: " + str(analysis.get("summary", "")),
        "Features: " + features,
        "Website overview: " + str(website.get("overview", "")),
        "Repository overview: " + str(repository.get("overview", "")),
        "Repository files: " + files,
    ]
    return "\n".join(lines)[:MAX_SUMMARY_CHARS]


def security_agent(state: AgentState) -> dict:
    sources = sorted(all_known_sources(state))
    prompt = PROMPT.replace(
        "__SOURCES__", "\n".join(sources) or "(no sources were read)"
    ).replace("__SUMMARY__", _summary_text(state))
    data = ask_model_json(prompt)
    names = source_names(state)
    concerns = finalize_items(
        list_of_dicts(data.get("concerns")),
        ("title", "source", "why_it_matters", "beginner_action"),
        names,
    )
    edge_cases = finalize_items(
        list_of_dicts(data.get("edge_cases")),
        ("case", "source", "why_it_matters"),
        names,
    )
    return {
        "security": {
            "status": "done",
            "disclaimer": SECURITY_DISCLAIMER,
            "concerns": concerns,
            "edge_cases": edge_cases,
        },
        "trace": [
            trace_item(
                "security_reviewer",
                "done",
                f"{len(concerns)} potential concern(s) and {len(edge_cases)} edge case(s). None verified.",
            )
        ],
    }