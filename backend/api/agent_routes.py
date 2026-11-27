"""API route for the multi-agent analysis. Only logged-in users can run it."""

from fastapi import APIRouter, Depends, Header, HTTPException

from backend.agents.graph import run_agent_analysis
from backend.api import auth_routes
from backend.schemas.agent import AgentAnalysisRequest, AgentAnalysisResponse
from backend.services.auth_service import session_user_id

agent_router = APIRouter(prefix="/api/v1", tags=["agents"])


def _bearer_token(authorization: str | None) -> str:
    """Returns the token from 'Authorization: Bearer <token>', or an empty string."""
    if not authorization or not authorization.startswith("Bearer "):
        return ""
    return authorization[len("Bearer "):].strip()


def require_login(authorization: str | None = Header(default=None)) -> int:
    """Returns the logged-in user's id. Without a valid session, the request stops here with 401."""
    user_id = session_user_id(_bearer_token(authorization), auth_routes.DB_PATH)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Please log in to run an agent analysis.")
    return user_id


@agent_router.post("/agent-analyses", response_model=AgentAnalysisResponse)
def create_agent_analysis(
    request: AgentAnalysisRequest,
    user_id: int = Depends(require_login),
) -> AgentAnalysisResponse:
    """Runs the LangGraph workflow: website and repository agents, analyst, security reviewer, validator."""
    payload = run_agent_analysis(request)
    return AgentAnalysisResponse(**payload)