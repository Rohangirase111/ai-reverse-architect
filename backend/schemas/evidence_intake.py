
from pydantic import BaseModel, Field

from backend.schemas.application import Evidence


class EvidenceIntakeResponse(BaseModel):
    app_name: str
    description: str
    evidence_count: int = Field(ge=1)
    evidence: list[Evidence]
    message: str
