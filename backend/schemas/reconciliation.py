
from typing import Literal

from pydantic import BaseModel, Field, field_validator


ClaimCategory = Literal[
    "observed",
    "inferred",
    "recommended",
    "unknown",
]


def validate_text(value: str) -> str:
    if not value.strip():
        raise ValueError(
            "Text must not be empty or whitespace-only."
        )

    return value.strip()


class EvidenceClaim(BaseModel):
    claim_id: str
    subject: str
    predicate: str
    value: str

    claim_type: ClaimCategory

    evidence_ids: list[str] = Field(default_factory=list)

    confidence: float | None = Field(
        default=None,
        ge=0,
        le=1,
    )

    confidence_rationale: str | None = None

    @field_validator(
        "claim_id",
        "subject",
        "predicate",
        "value",
    )
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return validate_text(value)


class Contradiction(BaseModel):
    contradiction_id: str
    claim_ids: list[str]
    description: str

    severity: Literal[
        "low",
        "medium",
        "high",
    ] = "medium"

    @field_validator(
        "contradiction_id",
        "description",
    )
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return validate_text(value)


class UnresolvedQuestion(BaseModel):
    question_id: str
    question: str

    related_claim_ids: list[str] = Field(
        default_factory=list
    )

    reason: str | None = None

    @field_validator(
        "question_id",
        "question",
    )
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return validate_text(value)


class ReconciliationReport(BaseModel):
    claims: list[EvidenceClaim] = Field(
        default_factory=list
    )

    contradictions: list[Contradiction] = Field(
        default_factory=list
    )

    unresolved_questions: list[UnresolvedQuestion] = Field(
        default_factory=list
    )

    # Batch 4: Evidence traceability metrics.
    total_claims: int = Field(
        default=0,
        ge=0,
    )

    supported_claims: int = Field(
        default=0,
        ge=0,
    )

    unsupported_claims: int = Field(
        default=0,
        ge=0,
    )

    # Percentage from 0 to 100.
    evidence_coverage: float = Field(
        default=0.0,
        ge=0,
        le=100,
    )
