
from pydantic import ValidationError

from backend.schemas.application import Feature


def test_invalid_claim_type_is_rejected():
    try:
        Feature(
            feature_id="f1",
            name="Payment",
            description="Payment feature",
            claim_type="guess",
        )
    except ValidationError:
        print("PASS: invalid claim type was rejected")
    else:
        raise AssertionError("Invalid claim type was accepted")


def test_invalid_confidence_is_rejected():
    try:
        Feature(
            feature_id="f2",
            name="Payment",
            description="Payment feature",
            claim_type="observed",
            confidence=1.5,
        )
    except ValidationError:
        print("PASS: invalid confidence was rejected")
    else:
        raise AssertionError("Invalid confidence was accepted")


if __name__ == "__main__":
    test_invalid_claim_type_is_rejected()
    test_invalid_confidence_is_rejected()
    print("All validation checks passed.")
