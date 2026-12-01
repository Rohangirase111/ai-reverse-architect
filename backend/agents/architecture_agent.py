"""Agent 3: Architecture Analyst. Reuses the existing analysis pipeline with website and repository evidence added.

The required fields are stated on every request. If Gemini's reply is still rejected because
required fields are missing, this agent asks once more and names the missing fields.
The strict schema is not weakened.
"""

from pydantic import ValidationError

from backend.agents.common import AgentStepError, trace_item
from backend.agents.state import MAX_ANALYST_ATTEMPTS, AgentState
from backend.schemas.analysis import AnalysisRequest
from backend.schemas.application import Evidence
from backend.services.analysis_service import analyze_application

MAX_EVIDENCE_CHARS = 4000
MAX_BASE_DESCRIPTION_CHARS = 3000
MAX_REQUEST_DESCRIPTION_CHARS = 5000
MAX_SCHEMA_RETRIES = 1
MAX_NOTES = 10

FALLBACK_DESCRIPTION = "No description was given by the user. Use only the evidence below."

REQUIRED_FIELDS_REMINDER = (
    "Every item must include every required field, with a real value and never an empty string:\n"
    "- components: component_id and name\n"
    "- relationships: source_id, target_id and relationship_type\n"
    "- data_entities: entity_id and name\n"
    "- workflows: every step must include action (one short sentence saying what happens in that step)"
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


def _schema_problems(exc: Exception) -> list[str] | None:
    """Returns the field problems when the error came from schema validation, otherwise None."""
    cause = exc.__cause__
    if not isinstance(cause, ValidationError):
        return None
    problems = []
    for err in cause.errors():
        path = ".".join(str(part) for part in err.get("loc", ())) or "(whole reply)"
        problems.append(f"{path}: {err.get('msg', 'invalid')}")
    return problems


def _description_with(base: str, validator_problems: list[str], schema_problems: list[str]) -> str:
    """Builds the description sent to Gemini. The required fields are always included.

    Order matters: the missing-field notes come before the reviewer notes, so they are
    not cut off when the text is shortened to the length limit.
    """
    text = base[:MAX_BASE_DESCRIPTION_CHARS]
    text += "\n\n" + REQUIRED_FIELDS_REMINDER
    if schema_problems:
        text += (
            "\n\nYour previous reply was missing required fields. Fix these:\n"
            + _bullets(schema_problems)
        )
    if validator_problems:
        text += (
            "\n\nReviewer notes from the previous attempt. Fix these in your answer:\n"
            + _bullets(validator_problems)
        )
    return text[:MAX_REQUEST_DESCRIPTION_CHARS]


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

    schema_problems: list[str] = []
    first_missing: list[str] = []
    schema_retries_used = 0
    response = None

    while response is None:
        request = AnalysisRequest(
            app_name=state["app_name"],
            description=_description_with(base, validator_problems, schema_problems),
            evidence=evidence,
        )
        try:
            response = analyze_application(request)
        except Exception as exc:
            problems = _schema_problems(exc)
            if problems is None:
                raise  # not a missing-field problem: fail as before
            if schema_retries_used >= MAX_SCHEMA_RETRIES:
                raise AgentStepError(
                    "Gemini's reply was still missing required fields: " + "; ".join(problems[:5])
                ) from exc
            schema_retries_used += 1
            first_missing = problems
            schema_problems = problems

    status = "retry" if previous_attempts >= 1 else "done"
    attempt_number = previous_attempts + 1
    detail = f"Attempt {attempt_number} of {MAX_ANALYST_ATTEMPTS} with {len(evidence)} evidence item(s)."
    if first_missing:
        detail += " First reply was missing required fields, so it was asked once more. Missing: " + "; ".join(
            first_missing[:5]
        )

    return {
        "analysis": response.model_dump(),
        "trace": [trace_item("architecture_analyst", status, detail)],
    }