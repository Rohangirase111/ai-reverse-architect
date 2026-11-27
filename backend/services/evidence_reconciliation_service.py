
from collections import defaultdict

from backend.schemas.application import Evidence
from backend.schemas.reconciliation import (
    Contradiction,
    EvidenceClaim,
    ReconciliationReport,
    UnresolvedQuestion,
)


SOURCE_WEIGHTS = {
    "screenshot": 0.85,
    "description": 0.65,
    "repository": 0.95,
    "website": 0.80,
    "figma": 0.80,
    "api_specification": 0.95,
    "other": 0.50,
}


def calculate_confidence(
    claim: EvidenceClaim,
    evidence_by_id: dict[str, Evidence],
) -> tuple[float, str]:

    if not claim.evidence_ids:
        return (
            0.0,
            "No supporting evidence was provided.",
        )

    supporting_evidence = []

    for evidence_id in claim.evidence_ids:
        item = evidence_by_id.get(evidence_id)

        if item is None:
            raise ValueError(
                f"Claim '{claim.claim_id}' references unknown "
                f"evidence ID '{evidence_id}'."
            )

        supporting_evidence.append(item)

    weights = [
        SOURCE_WEIGHTS.get(
            item.source_type.value,
            0.50,
        )
        for item in supporting_evidence
    ]

    average_weight = sum(weights) / len(weights)

    distinct_sources = {
        item.source_type.value
        for item in supporting_evidence
    }

    corroboration_bonus = max(
        0,
        len(distinct_sources) - 1,
    ) * 0.05

    confidence = min(
        0.99,
        average_weight + corroboration_bonus,
    )

    rationale = (
        f"Based on {len(supporting_evidence)} supporting evidence "
        f"item(s) from {len(distinct_sources)} distinct source type(s). "
        f"Average source weight: {average_weight:.2f}; "
        f"corroboration bonus: {corroboration_bonus:.2f}."
    )

    return round(confidence, 2), rationale


def detect_contradictions(
    claims: list[EvidenceClaim],
) -> list[Contradiction]:

    grouped_claims = defaultdict(list)

    for claim in claims:
        key = (
            claim.subject.casefold().strip(),
            claim.predicate.casefold().strip(),
        )

        grouped_claims[key].append(claim)

    contradictions = []
    counter = 1

    for group in grouped_claims.values():

        if len(group) < 2:
            continue

        for index, first_claim in enumerate(group):

            for second_claim in group[index + 1:]:

                if (
                    first_claim.value.casefold().strip()
                    == second_claim.value.casefold().strip()
                ):
                    continue

                first_confidence = (
                    first_claim.confidence or 0
                )

                second_confidence = (
                    second_claim.confidence or 0
                )

                if (
                    first_confidence >= 0.75
                    and second_confidence >= 0.75
                ):
                    severity = "high"

                elif (
                    first_confidence >= 0.50
                    or second_confidence >= 0.50
                ):
                    severity = "medium"

                else:
                    severity = "low"

                contradictions.append(
                    Contradiction(
                        contradiction_id=(
                            f"contradiction_{counter}"
                        ),
                        claim_ids=[
                            first_claim.claim_id,
                            second_claim.claim_id,
                        ],
                        description=(
                            f"Conflicting values for "
                            f"'{first_claim.subject}' "
                            f"and '{first_claim.predicate}': "
                            f"'{first_claim.value}' versus "
                            f"'{second_claim.value}'."
                        ),
                        severity=severity,
                    )
                )

                counter += 1

    return contradictions


def calculate_evidence_coverage(
    claims: list[EvidenceClaim],
) -> dict:
    """Calculate the percentage of claims with evidence references."""

    total_claims = len(claims)

    supported_claims = sum(
        1 for claim in claims
        if claim.evidence_ids
    )

    unsupported_claims = (
        total_claims - supported_claims
    )

    if total_claims == 0:
        coverage = 0.0
    else:
        coverage = (
            supported_claims / total_claims
        ) * 100

    return {
        "total_claims": total_claims,
        "supported_claims": supported_claims,
        "unsupported_claims": unsupported_claims,
        "evidence_coverage": round(coverage, 2),
    }


def reconcile_evidence(
    claims: list[EvidenceClaim],
    evidence: list[Evidence],
    unresolved_questions: list[UnresolvedQuestion] | None = None,
) -> ReconciliationReport:

    evidence_by_id = {
        item.evidence_id: item
        for item in evidence
    }

    if len(evidence_by_id) != len(evidence):
        raise ValueError(
            "Evidence IDs must be unique."
        )

    claim_ids = [
        claim.claim_id
        for claim in claims
    ]

    if len(claim_ids) != len(set(claim_ids)):
        raise ValueError(
            "Claim IDs must be unique."
        )

    processed_claims = []

    for claim in claims:

        confidence, rationale = calculate_confidence(
            claim,
            evidence_by_id,
        )

        processed_claims.append(
            claim.model_copy(
                update={
                    "confidence": confidence,
                    "confidence_rationale": rationale,
                }
            )
        )

    contradictions = detect_contradictions(
        processed_claims
    )

    available_claim_ids = {
        claim.claim_id
        for claim in processed_claims
    }

    questions = (
        unresolved_questions
        if unresolved_questions is not None
        else []
    )

    for question in questions:

        for claim_id in question.related_claim_ids:

            if claim_id not in available_claim_ids:
                raise ValueError(
                    f"Unresolved question '{question.question_id}' "
                    f"references unknown claim ID '{claim_id}'."
                )

    coverage_metrics = calculate_evidence_coverage(
        processed_claims
    )

    return ReconciliationReport(
        claims=processed_claims,
        contradictions=contradictions,
        unresolved_questions=questions,
        **coverage_metrics,
    )
