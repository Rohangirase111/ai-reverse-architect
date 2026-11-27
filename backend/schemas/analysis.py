
from pydantic import BaseModel, Field

from backend.schemas.application import (
    ApplicationModel,
    Evidence,
)


class AnalysisRequest(BaseModel):
    app_name: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=20, max_length=5000)
    evidence: list[Evidence] = Field(default_factory=list)


class AnalysisResponse(BaseModel):
    app_name: str
    summary: str
    features: list[str]
    status: str
    note: str

    application_model: ApplicationModel | None = None
