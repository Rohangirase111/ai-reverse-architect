"""Agent 5: Independent Validator and Critic. Plain Python checks. No AI is used here."""
import json

from backend.agents.common import list_of_dicts, list_of_strings, trace_item
from backend.agents.state import ALLOWED_LABELS, SECURITY_LABEL, AgentState

FORBIDDEN_PHRASES = (
    "vulnerability was found",
    "we found a vulnerability",
    "exploit confirmed",
    "penetration test was run",
    "penetration test was performed",
    "security audit passed",
)

# Labels the architecture step may use for features and components.
# "recommended" is allowed because the report shows it as "not from the source".
MODEL_ITEM_LABELS = ("observed", "inferred", "unknown", "recommended")


def _add_references(sources: set[str], items: list[dict]) -> None:
    """Adds each item's readable reference (for example a file URL), so it can be cited."""
    for item in items:
        reference = str(item.get("source_reference", "")).strip()
        if reference:
            sources.add(reference)


def website_sources(state: AgentState) -> set[str]:
    website = state.get("website") or {}
    sources: set[str] = set()
    if website.get("source_url"):
        sources.add(str(website["source_url"]))
    evidence = list_of_dicts(website.get("evidence"))
    for item in evidence:
        sources.add(str(item.get("evidence_id", "")))
    _add_references(sources, evidence)
    return sources


def repository_sources(state: AgentState) -> set[str]:
    repository = state.get("repository") or {}
    sources = set(list_of_strings(repository.get("files")))
    if repository.get("source_url"):
        sources.add(str(repository["source_url"]))
    evidence = list_of_dicts(repository.get("evidence"))
    for item in evidence:
        sources.add(str(item.get("evidence_id", "")))
    _add_references(sources, evidence)
    return sources


def all_known_sources(state: AgentState) -> set[str]:
    return website_sources(state) | repository_sources(state)


def _check_labelled(name: str, text: object, label: object, source: object, known: set[str]) -> list[str]:
    problems: list[str] = []
    if not str(text or "").strip():
        problems.append(f"{name} has no text.")
    if label not in ALLOWED_LABELS:
        problems.append(f"{name} has an invalid label {label!r}. Use observed, inferred or unknown.")
    if str(source) not in known:
        problems.append(f"{name} cites a source that was not read: {source!r}.")
    return problems


def _model_item_problems(model: dict, everything_known: set[str]) -> tuple[list[str], int]:
    """Checks the evidence list, features and components from the architecture step.
    Each feature and component needs an allowed label and must name evidence that exists.
    Returns (problems, number of checks run).
    """
    problems: list[str] = []
    checks = 0
    evidence = list_of_dicts(model.get("evidence"))
    evidence_ids = {str(item.get("evidence_id", "")) for item in evidence}
    for number, item in enumerate(evidence, start=1):
        checks += 1
        reference = str(item.get("source_reference", "")).strip()
        # Evidence without a link (for example the user's own description) is not checked here.
        if reference and reference not in everything_known:
            problems.append(f"Model evidence {number} cites a source that was not read: {reference!r}.")
    for kind, key in (("Feature", "features"), ("Component", "components")):
        for number, item in enumerate(list_of_dicts(model.get(key)), start=1):
            checks += 1
            name = str(item.get("name", "")).strip() or "unnamed"
            label = item.get("claim_type")
            if label not in MODEL_ITEM_LABELS:
                problems.append(f"{kind} {number} ({name}) has an invalid label {label!r}.")
            if label == "recommended":
                continue  # a suggestion, so no source is required
            linked = list_of_strings(item.get("evidence_ids"))
            if not linked:
                problems.append(f"{kind} {number} ({name}) names no source.")
            for evidence_id in linked:
                checks += 1
                if evidence_id not in evidence_ids:
                    problems.append(f"{kind} {number} ({name}) cites evidence that does not exist: {evidence_id!r}.")
    return problems, checks


def _requested_source_problems(state: AgentState) -> list[str]:
    """Reports a requested source that did not produce a result. Never passes it silently."""
    problems: list[str] = []
    repository = state.get("repository") or {}
    website = state.get("website") or {}
    if state.get("repo_url") and repository.get("status") != "done":
        reason = str(repository.get("reason", "")).strip()
        status = repository.get("status", "missing")
        message = f"The repository was requested but its analysis did not finish (status: {status})."
        if reason:
            message += f" Reason: {reason}"
        problems.append(message)
    if website.get("status") == "failed":
        reason = str(website.get("reason", "")).strip()
        message = "The website was requested but its analysis failed."
        if reason:
            message += f" Reason: {reason}"
        problems.append(message)
    return problems


def validator_agent(state: AgentState) -> dict:
    problems: list[str] = []
    checks = 0
    analysis = state.get("analysis")
    website = state.get("website") or {}
    repository = state.get("repository") or {}
    security = state.get("security") or {}
    journeys = state.get("journeys") or {}
    website_known = website_sources(state)
    repo_known = repository_sources(state)
    everything_known = website_known | repo_known

    checks += 1
    if not everything_known:
        problems.append("No website or repository text was read, so nothing could be checked.")

    checks += 1
    problems += _requested_source_problems(state)

    checks += 1
    if not analysis:
        problems.append("Architecture analysis is missing.")
    elif not str(analysis.get("summary", "")).strip():
        problems.append("Architecture analysis has an empty summary.")

    if isinstance(analysis, dict) and isinstance(analysis.get("application_model"), dict):
        model_problems, model_checks = _model_item_problems(analysis["application_model"], everything_known)
        problems += model_problems
        checks += model_checks

    for number, item in enumerate(list_of_dicts(website.get("items")), start=1):
        checks += 1
        problems += _check_labelled(
            f"Website item {number}", item.get("claim"), item.get("label"), item.get("source"), website_known
        )
    for number, item in enumerate(list_of_dicts(repository.get("file_guide")), start=1):
        checks += 1
        problems += _check_labelled(
            f"File guide item {number}", item.get("explanation"), item.get("label"), item.get("path"), repo_known
        )
    for path in list_of_strings(repository.get("reading_order")):
        checks += 1
        if path not in repo_known:
            problems.append(f"Reading order names a file that was not read: {path!r}.")
    for number, step in enumerate(list_of_dicts(repository.get("flow")), start=1):
        for path in list_of_strings(step.get("files")):
            checks += 1
            if path not in repo_known:
                problems.append(f"Flow step {number} names a file that was not read: {path!r}.")
    for number, term in enumerate(list_of_dicts(repository.get("glossary")), start=1):
        checks += 1
        if not str(term.get("meaning", "")).strip():
            problems.append(f"Glossary term {number} has no meaning.")
    for number, item in enumerate(list_of_dicts(journeys.get("items")), start=1):
        checks += 1
        problems += _check_labelled(
            f"Users and journeys item {number}", item.get("text"), item.get("label"), item.get("source"), everything_known
        )
    for number, concern in enumerate(list_of_dicts(security.get("concerns")), start=1):
        checks += 1
        if str(concern.get("source")) not in everything_known:
            problems.append(f"Security concern {number} cites a source that was not read.")
        if concern.get("label") != SECURITY_LABEL:
            problems.append(f"Security concern {number} does not use the required label.")

    checks += 1
    text = json.dumps(
        {
            "analysis": analysis,
            "website": website,
            "repository": repository,
            "security": security,
            "journeys": journeys,
        },
        default=str,
    ).lower()
    for phrase in FORBIDDEN_PHRASES:
        if phrase in text:
            problems.append(f"Forbidden claim wording found: {phrase!r}. Reword it as a potential concern.")

    passed = not problems
    return {
        "validation": {"passed": passed, "checks_run": checks, "problems": problems},
        "trace": [
            trace_item(
                "validator",
                "passed" if passed else "problems_found",
                f"{checks} check(s) run, {len(problems)} problem(s) found.",
            )
        ],
    }