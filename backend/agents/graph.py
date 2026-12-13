"""The LangGraph workflow that connects the agents.
Flow:
START -> website_agent and repository_agent (in parallel)
      -> evidence_gate: if no website or repository text was read, stop here (no AI calls)
      -> architecture_analyst -> users_journeys_analyst -> security_reviewer -> validator
      -> if the validator found problems: the flow runs once more (limit: one retry)
      -> END
"""
from langgraph.graph import END, START, StateGraph
from backend.agents.architecture_agent import architecture_agent
from backend.agents.common import trace_item
from backend.agents.dependencies import read_dependencies
from backend.agents.journeys_agent import journeys_agent
from backend.agents.system_flow_agent import system_flow_agent
from backend.agents.repository_agent import repository_agent
from backend.agents.security_agent import security_agent
from backend.agents.state import MAX_ANALYST_ATTEMPTS, AgentState
from backend.agents.trace_diagrams import build_generated_sections
from backend.agents.validator_agent import validator_agent
from backend.agents.website_agent import website_agent
from backend.config import get_settings
from backend.schemas.agent import AgentAnalysisRequest
NO_EVIDENCE_MESSAGE = "No website or repository text was read, so no analysis was made."
JOURNEYS_NODE = "users_journeys_analyst"
SYSTEM_FLOW_NODE = "system_flow_analyst"
def _failure_value(section: str, reason: str) -> object:
    if section == "analysis":
        return None
    if section == "validation":
        return {"passed": False, "problems": [], "error": reason}
    return {"status": "failed", "reason": reason}
def _guard(step: str, section: str, agent):
    """If one agent raises, record the failure in the trace and let the other agents keep running."""
    def guarded(state: AgentState) -> dict:
        try:
            return agent(state)
        except Exception as exc:  # the reason is recorded in the trace, not hidden
            reason = str(exc) or type(exc).__name__
            return {
                section: _failure_value(section, reason),
                "trace": [trace_item(step, "failed", reason)],
            }
    return guarded
def _counting(agent):
    """Counts how many times the Architecture Analyst has run."""
    def counted(state: AgentState) -> dict:
        update = agent(state)
        return {**update, "attempts": state.get("attempts", 0) + 1}
    return counted
def _no_system_flow(state: AgentState) -> dict:
    """Used only when a caller passes its own nodes without the target system step. Adds nothing."""
    return {}


def _no_journeys(state: AgentState) -> dict:
    """Used only when a caller passes its own nodes without the users and journeys step. Adds nothing."""
    return {}
def has_evidence(state: AgentState) -> bool:
    """True when at least one website or repository text item was read."""
    website = state.get("website") or {}
    repository = state.get("repository") or {}
    return bool(website.get("evidence")) or bool(repository.get("evidence"))
def evidence_gate(state: AgentState) -> dict:
    """Runs after both reading branches. Stops the workflow when nothing was read."""
    if has_evidence(state):
        return {"trace": [trace_item("evidence_gate", "passed", "Text was read from at least one source.")]}
    reasons = []
    for section in ("website", "repository"):
        reason = (state.get(section) or {}).get("reason")
        if reason:
            reasons.append(str(reason))
    detail = NO_EVIDENCE_MESSAGE + (" " + " ".join(reasons) if reasons else "")
    return {
        "validation": {"passed": False, "checks_run": 0, "problems": [detail]},
        "trace": [trace_item("evidence_gate", "stopped", detail)],
    }
def route_after_evidence(state: AgentState) -> str:
    return "architecture_analyst" if has_evidence(state) else END
def default_nodes() -> dict:
    return {
        "website_agent": _guard("website_agent", "website", website_agent),
        "repository_agent": _guard("repository_agent", "repository", repository_agent),
        "architecture_analyst": _guard("architecture_analyst", "analysis", architecture_agent),
        JOURNEYS_NODE: _guard(JOURNEYS_NODE, "journeys", journeys_agent),
        SYSTEM_FLOW_NODE: _guard(SYSTEM_FLOW_NODE, "system_flow", system_flow_agent),
        "security_reviewer": _guard("security_reviewer", "security", security_agent),
        "validator": _guard("validator", "validation", validator_agent),
    }
def route_after_validation(state: AgentState) -> str:
    problems = (state.get("validation") or {}).get("problems", [])
    if problems and state.get("analysis") and state.get("attempts", 0) < MAX_ANALYST_ATTEMPTS:
        return "architecture_analyst"
    return END
def build_agent_graph(nodes: dict | None = None):
    registry = dict(nodes) if nodes is not None else default_nodes()
    registry["architecture_analyst"] = _counting(registry["architecture_analyst"])
    registry.setdefault(JOURNEYS_NODE, _no_journeys)
    registry.setdefault(SYSTEM_FLOW_NODE, _no_system_flow)
    builder = StateGraph(AgentState)
    for name, agent in registry.items():
        builder.add_node(name, agent)
    builder.add_node("evidence_gate", evidence_gate)
    builder.add_edge(START, "website_agent")
    builder.add_edge(START, "repository_agent")
    builder.add_edge(["website_agent", "repository_agent"], "evidence_gate")
    builder.add_conditional_edges("evidence_gate", route_after_evidence)
    builder.add_edge("architecture_analyst", JOURNEYS_NODE)
    builder.add_edge(JOURNEYS_NODE, SYSTEM_FLOW_NODE)
    builder.add_edge(SYSTEM_FLOW_NODE, "security_reviewer")
    builder.add_edge("security_reviewer", "validator")
    builder.add_conditional_edges("validator", route_after_validation)
    return builder.compile()
def _build_payload(app_name: str, final_state: dict) -> dict:
    analysis = final_state.get("analysis")
    validation = final_state.get("validation") or {
        "passed": False,
        "problems": [],
        "error": "The validator did not run.",
    }
    if analysis is None:
        status = "failed" if has_evidence(final_state) else "insufficient_evidence"
    elif validation.get("passed"):
        status = "complete"
    else:
        status = "complete_with_problems"
    settings = get_settings()
    dependencies = read_dependencies(final_state.get("repository") or {})
    generated = build_generated_sections(
        {
            "status": status,
            "trace": final_state.get("trace", []),
            "repository": final_state.get("repository"),
            "website": final_state.get("website"),
            "dependencies": dependencies,
        }
    )
    return {
        "app_name": app_name,
        "status": status,
        "provider": {"name": settings.ai_provider, "model": settings.gemini_model},
        "trace": final_state.get("trace", []),
        "website": final_state.get("website"),
        "repository": final_state.get("repository"),
        "analysis": analysis,
        "journeys": final_state.get("journeys"),
        "system_flow": final_state.get("system_flow"),
        "security": final_state.get("security"),
        "validation": validation,
        "dependencies": dependencies,
        "generated": generated,
    }
def run_agent_analysis(request: AgentAnalysisRequest, nodes: dict | None = None) -> dict:
    """Runs the whole workflow once and returns the payload used by the API route."""
    graph = build_agent_graph(nodes)
    initial_state: AgentState = {
        "app_name": request.app_name,
        "description": request.description,
        "website_url": request.website_url,
        "repo_url": request.repo_url,
        "attempts": 0,
        "trace": [
            trace_item("start", "started", "Analysis started. The website and repository branches run in parallel.")
        ],
    }
    final_state = graph.invoke(initial_state)
    return _build_payload(request.app_name, final_state)