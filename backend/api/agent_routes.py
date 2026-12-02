"""API routes for the multi-agent analysis.
Only logged-in users can run it. Each user has a daily limit, and each user sees only their own saved runs.
Two ways to start a run:
- POST /api/v1/agent-analyses: JSON with text and URLs.
- POST /api/v1/agent-analyses/form: form fields plus up to 10 screenshots.
The LangGraph workflow runs first. Then these steps run and are recorded in the trace:
screenshot reading (Gemini vision), diagram drafting (Gemini), and building the data-based sections
(sequence, state, table and endpoint data from the run itself). If one step fails, the run still
completes, and the failure is shown in the trace and the report.
"""
import json

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Response, UploadFile
from pydantic import ValidationError

from backend.agents.diagram_agent import build_diagrams
from backend.agents.generated_diagrams import merge_generated_diagrams
from backend.agents.graph import run_agent_analysis
from backend.agents.screenshot_agent import MAX_IMAGE_BYTES, MAX_IMAGES, describe_screenshots
from backend.agents.trace_diagrams import build_generated_sections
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


def _step(step: str, status: str, detail: str) -> dict:
    return {"step": step, "status": status, "detail": detail}


def _analysis_text(payload: dict) -> str:
    """The only text the diagram drafter sees: the website overview and the analysis JSON."""
    parts: list[str] = []
    overview = str((payload.get("website") or {}).get("overview") or "").strip()
    if overview:
        parts.append("Website overview: " + overview)
    analysis = payload.get("analysis")
    if analysis:
        parts.append(json.dumps(analysis, ensure_ascii=False, default=str))
    return "\n\n".join(parts)


def _run_screenshot_step(payload: dict, images: list[tuple[str, bytes]]) -> None:
    """Reads the screenshots with Gemini vision and records the result in the trace."""
    if not images:
        return
    try:
        items, problems = describe_screenshots(images)
    except Exception as exc:
        reason = str(exc) or type(exc).__name__
        payload["screenshots"] = {"status": "failed", "count": len(images), "items": [], "problems": [reason]}
        payload["trace"].append(_step("screenshot_reader", "failed", f"Screenshots were not read: {reason}"))
        return
    payload["screenshots"] = {"status": "done", "count": len(images), "items": items, "problems": problems}
    detail = f"Read {len(images)} screenshot(s) and produced {len(items)} labelled item(s)."
    if problems:
        detail += " Skipped or unclear: " + " ".join(problems)
    payload["trace"].append(_step("screenshot_reader", "done", detail))


def _run_diagram_step(payload: dict) -> None:
    """Drafts Mermaid diagrams from the analysis and records the result in the trace."""
    text = _analysis_text(payload)
    if not text:
        payload["diagrams"] = {
            "status": "skipped",
            "items": [],
            "problems": ["No analysis was produced, so there was nothing to draw from."],
        }
        payload["trace"].append(_step("diagram_drafter", "skipped", "No analysis was produced, so no diagrams were drawn."))
        return
    try:
        items, problems = build_diagrams(text)
    except Exception as exc:
        reason = str(exc) or type(exc).__name__
        payload["diagrams"] = {"status": "failed", "items": [], "problems": [reason]}
        payload["trace"].append(_step("diagram_drafter", "failed", f"Diagrams were not drawn: {reason}"))
        return
    status = "done" if items else "no_diagrams"
    payload["diagrams"] = {"status": status, "items": items, "problems": problems}
    detail = f"Drew {len(items)} diagram(s). Each is labelled inferred."
    if problems:
        detail += " " + " ".join(problems)
    payload["trace"].append(_step("diagram_drafter", status, detail))


def _add_generated_sections(payload: dict) -> None:
    """Builds the sequence, state, table and endpoint data from the final trace and the files that were read.
    Runs after the other steps, so the sequence and state diagrams include every step.
    The data-built diagrams replace any model diagram of the same kind. A failure is recorded and the run still completes.
    """
    try:
        payload["generated"] = build_generated_sections(
            {
                "status": payload.get("status"),
                "trace": payload.get("trace", []),
                "repository": payload.get("repository"),
                "website": payload.get("website"),
                "dependencies": payload.get("dependencies") or [],
            }
        )
        merge_generated_diagrams(payload)
    except Exception as exc:
        reason = str(exc) or type(exc).__name__
        payload["trace"].append(_step("report_sections", "failed", f"Sections built from the run data were not made: {reason}"))


def _run_and_save(request: AgentAnalysisRequest, user_id: int, images: list[tuple[str, bytes]]) -> AgentAnalysisResponse:
    """Checks the daily limit, runs the workflow and the extra steps, then saves the result for this user.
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
        _run_screenshot_step(payload, images)
        _run_diagram_step(payload)
        _add_generated_sections(payload)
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


@agent_router.post("/agent-analyses", response_model=AgentAnalysisResponse)
def create_agent_analysis(
    request: AgentAnalysisRequest,
    user_id: int = Depends(require_login),
) -> AgentAnalysisResponse:
    """Runs the analysis from JSON text and URLs (no screenshots)."""
    return _run_and_save(request, user_id, [])


@agent_router.post("/agent-analyses/form", response_model=AgentAnalysisResponse)
def create_agent_analysis_form(
    app_name: str = Form(..., min_length=1, max_length=100),
    description: str = Form(default="", max_length=5000),
    website_url: str = Form(default="", max_length=2000),
    repo_url: str = Form(default="", max_length=2000),
    screenshots: list[UploadFile] = File(default=[]),
    user_id: int = Depends(require_login),
) -> AgentAnalysisResponse:
    """Runs the analysis from the New report form: text, URLs and up to 10 screenshots.
    Screenshots are read in memory and sent to Gemini. They are not saved to disk by this route.
    """
    if len(screenshots) > MAX_IMAGES:
        raise HTTPException(status_code=422, detail=f"Upload at most {MAX_IMAGES} screenshots.")
    try:
        request = AgentAnalysisRequest(
            app_name=app_name,
            description=description,
            website_url=website_url,
            repo_url=repo_url,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()[0]["msg"]) from exc
    images: list[tuple[str, bytes]] = []
    for upload in screenshots:
        if not upload.filename:
            continue  # an empty file slot in the form
        # Read one byte past the limit, so an oversized file is detected and skipped.
        images.append((upload.filename, upload.file.read(MAX_IMAGE_BYTES + 1)))
    return _run_and_save(request, user_id, images)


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