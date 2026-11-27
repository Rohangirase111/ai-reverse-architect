
from backend.schemas.application import (
    Evidence,
    EvidenceSourceType,
)

from backend.schemas.reconciliation import (
    EvidenceClaim,
)

from backend.services.evidence_reconciliation_service import (
    calculate_evidence_coverage,
    reconcile_evidence,
)


def make_evidence():
    return Evidence(
        evidence_id="evidence_1",
        source_type=EvidenceSourceType.SCREENSHOT,
        description="Dashboard screenshot",
    )


def make_claim(
    claim_id,
    evidence_ids=None,
):
    return EvidenceClaim(
        claim_id=claim_id,
        subject="User",
        predicate="can access",
        value="Dashboard",
        claim_type="observed",
        evidence_ids=(
            [] if evidence_ids is None else evidence_ids
        ),
    )


def test_evidence_coverage_with_all_supported_claims():

    claims = [
        make_claim("claim_1", ["evidence_1"]),
        make_claim("claim_2", ["evidence_1"]),
    ]

    result = calculate_evidence_coverage(claims)

    assert result["total_claims"] == 2
    assert result["supported_claims"] == 2
    assert result["unsupported_claims"] == 0
    assert result["evidence_coverage"] == 100.0


def test_evidence_coverage_with_unsupported_claims():

    claims = [
        make_claim("claim_1", ["evidence_1"]),
        make_claim("claim_2"),
    ]

    result = calculate_evidence_coverage(claims)

    assert result["total_claims"] == 2
    assert result["supported_claims"] == 1
    assert result["unsupported_claims"] == 1
    assert result["evidence_coverage"] == 50.0


def test_evidence_coverage_with_no_claims():

    result = calculate_evidence_coverage([])

    assert result["total_claims"] == 0
    assert result["supported_claims"] == 0
    assert result["unsupported_claims"] == 0
    assert result["evidence_coverage"] == 0.0


def test_reconciliation_report_contains_coverage_metrics():

    claims = [
        make_claim("claim_1", ["evidence_1"]),
        make_claim("claim_2"),
        make_claim("claim_3", ["evidence_1"]),
    ]

    report = reconcile_evidence(
        claims=claims,
        evidence=[make_evidence()],
    )

    assert report.total_claims == 3
    assert report.supported_claims == 2
    assert report.unsupported_claims == 1
    assert report.evidence_coverage == 66.67
