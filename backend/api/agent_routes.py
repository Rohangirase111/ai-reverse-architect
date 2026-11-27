"""API route for the multi-agent analysis."""

from fastapi import APIRouter

from backend.agents.graph import run_agent_analysis
from backend.schemas.agent import AgentAnalysisRequest, AgentAnalysisResponse

agent_router = APIRouter(prefix="/api/v1", tags=["agents"])


@agent_router.post("/agent-analyses", response_model=AgentAnalysisResponse)
def create_agent_analysis(request: AgentAnalysisRequest) -> AgentAnalysisResponse:
    """Runs the LangGraph workflow: website and repository agents, analyst, security reviewer, validator."""
    payload = run_agent_analysis(request)
    return AgentAnalysisResponse(**payload)