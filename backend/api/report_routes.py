"""Report downloads. The browser sends a finished agent result back and the server formats it.
No AI call is made here, so a download uses no Gemini quota."""

from fastapi import APIRouter, Body, Depends, Header, HTTPException
from fastapi.responses import Response

from backend.agents.report import build_json_export, build_manifest, build_markdown_report
from backend.api import auth_routes
from backend.services.auth_service import session_user_id

report_router = APIRouter(prefix="/api/v1/agent-reports", tags=["agent reports"])


def require_user(authorization: str | None = Header(default=None)) -> int:
    """Only logged-in users can download reports."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Please log in to download a report.")
    token = authorization[len("Bearer "):].strip()
    user_id = session_user_id(token, auth_routes.DB_PATH)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Please log in to download a report.")
    return user_id


def _checked(payload: dict) -> dict:
    if not isinstance(payload.get("trace"), list) or not payload.get("app_name"):
        raise HTTPException(
            status_code=422,
            detail="Send a finished agent result. It needs app_name and trace.",
        )
    return payload


def _file(content: str, media_type: str, file_name: str) -> Response:
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )


@report_router.post("/markdown")
def markdown_report(payload: dict = Body(...), _user_id: int = Depends(require_user)) -> Response:
    checked = _checked(payload)
    return _file(build_markdown_report(checked), "text/markdown; charset=utf-8", "report.md")


@report_router.post("/json")
def json_report(payload: dict = Body(...), _user_id: int = Depends(require_user)) -> Response:
    checked = _checked(payload)
    return _file(build_json_export(checked), "application/json; charset=utf-8", "analysis.json")


@report_router.post("/manifest")
def manifest_report(payload: dict = Body(...), _user_id: int = Depends(require_user)) -> Response:
    checked = _checked(payload)
    manifest_text = build_json_export(build_manifest(checked))
    return _file(manifest_text, "application/json; charset=utf-8", "manifest.json")