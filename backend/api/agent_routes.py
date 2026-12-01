"""API routes for the multi-agent analysis.

Only logged-in users can run it. Each user has a daily limit, and each user sees only their own saved runs.
"""

from fastapi import APIRouter, Depends, Header, HTTPException, Response

from backend.agents.graph import run_agent_analysis
from backend.api import auth_routes
from backend.schemas.agent import AgentAnalysisRequest, AgentAnalysisResponse
from backend.services import agent_store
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
    """Runs the LangGraph workflow, then saves the result for this user.

    The daily limit is checked first, so a refused run makes no Gemini call.
    A run that fails is saved as 'failed' so it still counts against the limit.
    """
    used_today = agent_store.count_runs_today(user_id, auth_routes.DB_PATH)
    if used_today >= agent_store.DAILY_RUN_LIMIT:
        raise HTTPException(
            status_code=429,
            detail=f"You have used all {agent_store.DAILY_RUN_LIMIT} agent runs for today. Try again tomorrow.",
        )

    try:
        payload = run_agent_analysis(request)
        response = AgentAnalysisResponse(**payload)
    except Exception:
        agent_store.save_run(user_id, request.app_name, "failed", "{}", auth_routes.DB_PATH)
        raise

    agent_store.save_run(
        user_id,
        request.app_name,
        response.status,
        response.model_dump_json(),
        auth_routes.DB_PATH,
    )
    return response


@agent_router.get("/agent-runs")
def list_saved_runs(user_id: int = Depends(require_login)) -> list[dict]:
    """Returns this user's saved runs, newest first. Each item has id, app_name, status and created_at."""
    return agent_store.list_runs(user_id, auth_routes.DB_PATH)


@agent_router.get("/agent-runs/{run_id}")
def get_saved_run(run_id: int, user_id: int = Depends(require_login)) -> Response:
    """Returns one saved run as JSON, but only if it belongs to this user."""
    saved_json = agent_store.get_run_json(user_id, run_id, auth_routes.DB_PATH)
    if saved_json is None:
        raise HTTPException(status_code=404, detail="That saved run was not found.")
    return Response(content=saved_json, media_type="application/json")