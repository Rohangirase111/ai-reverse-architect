from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from backend.providers.base import AIProviderError
from backend.schemas.analysis import AnalysisRequest, AnalysisResponse
from backend.schemas.evidence_intake import EvidenceIntakeResponse
from backend.services.analysis_service import analyze_application
from backend.services.evidence_intake_service import register_evidence

router = APIRouter(prefix="/api/v1", tags=["Analysis"])


@router.post("/analyses", response_model=AnalysisResponse)
def create_analysis(request: AnalysisRequest) -> AnalysisResponse:
    try:
        return analyze_application(request)
    except AIProviderError as exc:
        raise HTTPException(
            status_code=502,
            detail="AI analysis could not be completed. Check the AI provider configuration and try again.",
        ) from exc


@router.post(
    "/evidence",
    response_model=EvidenceIntakeResponse,
    tags=["Evidence Intake"],
)
async def create_evidence(
    app_name: str = Form(..., min_length=1, max_length=100),
    description: str = Form(..., min_length=20, max_length=5000),
    screenshots: list[UploadFile] = File(default=[]),
) -> EvidenceIntakeResponse:
    app_name = app_name.strip()
    description = description.strip()

    if not app_name:
        raise HTTPException(
            status_code=422,
            detail="Application name must not be blank.",
        )

    if not description:
        raise HTTPException(
            status_code=422,
            detail="Description must not be blank.",
        )

    evidence = await register_evidence(
        app_name=app_name,
        description=description,
        screenshots=screenshots,
    )

    return EvidenceIntakeResponse(
        app_name=app_name,
        description=description,
        evidence_count=len(evidence),
        evidence=[
            item.model_dump(mode="json") for item in evidence
        ],
        message="Evidence accepted and registered successfully.",
    )