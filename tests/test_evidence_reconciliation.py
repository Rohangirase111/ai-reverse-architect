
import pytest

from backend.schemas.application import (
    Evidence,
    EvidenceSourceType,
)
from backend.schemas.reconciliation import (
    EvidenceClaim,
    UnresolvedQuestion,
)
from backend.services.evidence_reconciliation_service import (
    reconcile_evidence,
)


def make_evidence(
    evidence_id="evidence_1",
    source_type=EvidenceSourceType.SCREENSHOT,
):
    return Evidence(
        evidence_id=evidence_id,
        source_type=source_type,
        description="Supporting application evidence",
    )


def make_claim(
    claim_id="claim_1",
    value="Dashboard",
    evidence_ids=None,
):
    return EvidenceClaim(
        claim_id=claim_id,
        subject="User",
        predicate="can access",
        value=value,
        claim_type="observed",
        evidence_ids=(
        ["evidence_1"] if evidence_ids is None else evidence_ids
    ),
    )


def test_confidence_is_calculated_from_screenshot():
    report = reconcile_evidence(
        claims=[make_claim()],
        evidence=[make_evidence()],
    )

    assert report.claims[0].confidence == 0.85
    assert report.claims[0].confidence_rationale is not None


def test_multiple_source_types_add_corroboration_bonus():
    report = reconcile_evidence(
        claims=[make_claim(
            evidence_ids=["evidence_1", "evidence_2"]
        )],
        evidence=[
            make_evidence(),
            make_evidence(
                "evidence_2",
                EvidenceSourceType.DESCRIPTION,
            ),
        ],
    )

    assert report.claims[0].confidence == 0.80


def test_claim_without_evidence_has_zero_confidence():
    claim = make_claim(evidence_ids=[])

    report = reconcile_evidence(
        claims=[claim],
        evidence=[],
    )

    assert report.claims[0].confidence == 0.0


def test_unknown_evidence_reference_is_rejected():
    claim = make_claim(
        evidence_ids=["missing_evidence"]
    )

    with pytest.raises(
        ValueError,
        match="references unknown evidence ID",
    ):
        reconcile_evidence(
            claims=[claim],
            evidence=[],
        )


def test_conflicting_claims_are_detected():
    claims = [
        make_claim("claim_1", "Dashboard"),
        make_claim("claim_2", "Admin panel"),
    ]

    report = reconcile_evidence(
        claims=claims,
        evidence=[make_evidence()],
    )

    assert len(report.contradictions) == 1
    assert report.contradictions[0].claim_ids == [
        "claim_1",
        "claim_2",
    ]


def test_same_claim_values_do_not_create_contradiction():
    claims = [
        make_claim("claim_1", "Dashboard"),
        make_claim("claim_2", "Dashboard"),
    ]

    report = reconcile_evidence(
        claims=claims,
        evidence=[make_evidence()],
    )

    assert report.contradictions == []


def test_duplicate_claim_ids_are_rejected():
    claims = [
        make_claim("claim_1"),
        make_claim("claim_1", "Admin panel"),
    ]

    with pytest.raises(
        ValueError,
        match="Claim IDs must be unique",
    ):
        reconcile_evidence(
            claims=claims,
            evidence=[make_evidence()],
        )


def test_unresolved_questions_are_included():
    question = UnresolvedQuestion(
        question_id="question_1",
        question="Does the application support multiple roles?",
        related_claim_ids=["claim_1"],
        reason="No role-management screen was supplied.",
    )

    report = reconcile_evidence(
        claims=[make_claim()],
        evidence=[make_evidence()],
        unresolved_questions=[question],
    )

    assert len(report.unresolved_questions) == 1
    assert (
        report.unresolved_questions[0].question_id
        == "question_1"
    )


def test_unresolved_question_rejects_unknown_claim():
    question = UnresolvedQuestion(
        question_id="question_1",
        question="Is payment supported?",
        related_claim_ids=["missing_claim"],
    )

    with pytest.raises(
        ValueError,
        match="references unknown claim ID",
    ):
        reconcile_evidence(
            claims=[],
            evidence=[],
            unresolved_questions=[question],
        )
