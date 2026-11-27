"""Agent 3: Architecture Analyst. Reuses the existing analysis pipeline with website and repository evidence added."""

from backend.agents.common import trace_item
from backend.agents.state import MAX_ANALYST_ATTEMPTS, AgentState
from backend.schemas.analysis import AnalysisRequest
from backend.schemas.application import Evidence
from backend.services.analysis_service import analyze_application

MAX_EVIDENCE_CHARS = 4000
MAX_BASE_DESCRIPTION_CHARS = 3000
MAX_REQUEST_DESCRIPTION_CHARS = 5000
FALLBACK_DESCRIPTION = "No description was given by the user. Use only the evidence below."


def _to_evidence(item: dict) -> Evidence:
    return Evidence(
        evidence_id=item["evidence_id"],
        source_type=item["source_type"],
        description=str(item["description"])[:MAX_EVIDENCE_CHARS],
        source_reference=item["source_reference"],
    )


def architecture_agent(state: AgentState) -> dict:
    website = state.get("website") or {}
    repository = state.get("repository") or {}
    evidence_items = list(website.get("evidence", [])) + list(repository.get("evidence", []))
    evidence = [_to_evidence(item) for item in evidence_items]

    description = (state.get("description") or "").strip()
    if len(description) < 20:
        description = FALLBACK_DESCRIPTION
    text = description[:MAX_BASE_DESCRIPTION_CHARS]

    previous_attempts = state.get("attempts", 0)
    problems: list[str] = []
    if previous_attempts >= 1:
        problems = list((state.get("validation") or {}).get("problems", []))
    if problems:
        notes = "\n".join(f"- {problem}" for problem in problems[:10])
        text += "\n\nReviewer notes from the previous attempt. Fix these in your answer:\n" + notes

    request = AnalysisRequest(
        app_name=state["app_name"],
        description=text[:MAX_REQUEST_DESCRIPTION_CHARS],
        evidence=evidence,
    )
    response = analyze_application(request)

    status = "retry" if previous_attempts >= 1 else "done"
    attempt_number = previous_attempts + 1
    return {
        "analysis": response.model_dump(),
        "trace": [
            trace_item(
                "architecture_analyst",
                status,
                f"Attempt {attempt_number} of {MAX_ANALYST_ATTEMPTS} with {len(evidence)} evidence item(s).",
            )
        ],
    }