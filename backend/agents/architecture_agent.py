"""Agent 3: Architecture Analyst. Reuses the existing analysis pipeline with website and repository evidence added.

If Gemini's reply is not valid JSON, or is rejected because required fields are missing,
this agent asks once more and says what was wrong. The strict schema is not weakened.
"""

import json

from pydantic import ValidationError

from backend.agents.common import AgentStepError, trace_item
from backend.agents.state import MAX_ANALYST_ATTEMPTS, AgentState
from backend.schemas.analysis import AnalysisRequest
from backend.schemas.application import Evidence
from backend.services.analysis_service import analyze_application

MAX_EVIDENCE_CHARS = 4000
MAX_BASE_DESCRIPTION_CHARS = 3000
MAX_REQUEST_DESCRIPTION_CHARS = 5000
MAX_RETRIES = 1
MAX_NOTES = 10

FALLBACK_DESCRIPTION = "No description was given by the user. Use only the evidence below."

REQUIRED_FIELDS_REMINDER = (
    "Every item must include every required field, with a real value and never an empty string:\n"
    "- components: component_id and name\n"
    "- relationships: source_id, target_id and relationship_type\n"
    "- data_entities: entity_id and name\n"
    "- workflows: every step must include action (one short sentence saying what happens in that step)"
)

JSON_REMINDER = (
    "Return ONLY one JSON object. No text before or after it. No Markdown code fences. "
    "Close every list and every object. Keep the reply short enough to finish."
)


def _to_evidence(item: dict) -> Evidence:
    return Evidence(
        evidence_id=item["evidence_id"],
        source_type=item["source_type"],
        description=str(item["description"])[:MAX_EVIDENCE_CHARS],
        source_reference=item["source_reference"],
    )


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items[:MAX_NOTES])


def _problem_kind(exc: Exception) -> tuple[str, list[str]] | None:
    """Says what kind of reply problem happened, or None if it is a different error.

    Returns ("json", notes) when the reply was not valid JSON,
    ("schema", notes) when required fields were missing or wrong,
    otherwise None so the error is raised as before.
    """
    cause = exc.__cause__
    if isinstance(cause, json.JSONDecodeError):
        return "json", [JSON_REMINDER]
    if isinstance(cause, ValidationError):
        problems = []
        for err in cause.errors():
            path = ".".join(str(part) for part in err.get("loc", ())) or "(whole reply)"
            problems.append(f"{path}: {err.get('msg', 'invalid')}")
        return "schema", problems
    return None


def _description_with(
    base: str,
    validator_problems: list[str],
    retry_kind: str,
    retry_problems: list[str],
) -> str:
    """Builds the description sent to Gemini. The required fields are always included.

    The retry notes come before the reviewer notes, so they are not cut off by the length limit.
    """
    text = base[:MAX_BASE_DESCRIPTION_CHARS]
    text += "\n\n" + REQUIRED_FIELDS_REMINDER
    if retry_kind == "json":
        text += "\n\nYour previous reply was not valid JSON. Fix this:\n" + _bullets(retry_problems)
    elif retry_kind == "schema":
        text += "\n\nYour previous reply was missing required fields. Fix these:\n" + _bullets(retry_problems)
    if validator_problems:
        text += (
            "\n\nReviewer notes from the previous attempt. Fix these in your answer:\n"
            + _bullets(validator_problems)
        )
    return text[:MAX_REQUEST_DESCRIPTION_CHARS]


def _with_filled_labels(analysis: dict) -> dict:
    """Gives "inferred" to each feature or component that has no label.
    The model drew these from the sources, so "inferred" is the honest label. This runs before the validator."""
    model = analysis.get("application_model")
    if isinstance(model, dict):
        for key in ("features", "components"):
            for item in model.get(key) or []:
                if isinstance(item, dict) and not item.get("claim_type"):
                    item["claim_type"] = "inferred"
    return analysis


def architecture_agent(state: AgentState) -> dict:
    website = state.get("website") or {}
    repository = state.get("repository") or {}
    evidence_items = list(website.get("evidence", [])) + list(repository.get("evidence", []))
    evidence = [_to_evidence(item) for item in evidence_items]

    description = (state.get("description") or "").strip()
    if len(description) < 20:
        description = FALLBACK_DESCRIPTION
    base = description

    previous_attempts = state.get("attempts", 0)
    validator_problems: list[str] = []
    if previous_attempts >= 1:
        validator_problems = list((state.get("validation") or {}).get("problems", []))[:MAX_NOTES]

    retry_kind = ""
    retry_problems: list[str] = []
    retries_used = 0
    retry_note = ""
    response = None

    while response is None:
        request = AnalysisRequest(
            app_name=state["app_name"],
            description=_description_with(base, validator_problems, retry_kind, retry_problems),
            evidence=evidence,
        )
        try:
            response = analyze_application(request)
        except Exception as exc:
            found = _problem_kind(exc)
            if found is None:
                raise  # not a reply problem: fail as before
            kind, problems = found
            if retries_used >= MAX_RETRIES:
                if kind == "json":
                    message = "Gemini's reply was still not valid JSON after one retry."
                else:
                    message = "Gemini's reply was still missing required fields: " + "; ".join(problems[:5])
                raise AgentStepError(message) from exc
            retries_used += 1
            retry_kind, retry_problems = kind, problems
            if kind == "json":
                retry_note = "The first reply was not valid JSON, so it was asked once more."
            else:
                retry_note = (
                    "The first reply was missing required fields, so it was asked once more. Missing: "
                    + "; ".join(problems[:5])
                )

    status = "retry" if previous_attempts >= 1 else "done"
    attempt_number = previous_attempts + 1
    detail = f"Attempt {attempt_number} of {MAX_ANALYST_ATTEMPTS} with {len(evidence)} evidence item(s)."
    if retry_note:
        detail += " " + retry_note

    return {
        "analysis": _with_filled_labels(response.model_dump()),
        "trace": [trace_item("architecture_analyst", status, detail)],
    }