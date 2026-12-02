import pytest
from pydantic import ValidationError

from backend.schemas.application import ApplicationModel


def test_object_uncertainty_becomes_plain_sentence():
    model = ApplicationModel(
        app_name="Test App",
        uncertainties=[
            {"text": "The login flow is not clear.", "label": "unknown"}
        ],
    )
    assert model.uncertainties == ["The login flow is not clear."]


def test_mixed_uncertainties_all_become_text():
    model = ApplicationModel(
        app_name="Test App",
        uncertainties=[
            "Plain sentence.",
            {"description": "Object sentence.", "source": "README.md"},
            None,
            42,
            "   ",
        ],
    )
    assert model.uncertainties == [
        "Plain sentence.",
        "Object sentence.",
        "42",
    ]


def test_object_without_known_text_key_uses_its_text_values():
    model = ApplicationModel(
        app_name="Test App",
        uncertainties=[{"claim": "Data may be missing.", "label": "unknown"}],
    )
    assert model.uncertainties == ["Data may be missing."]


def test_other_fields_stay_strict():
    with pytest.raises(ValidationError):
        ApplicationModel(app_name="   ", uncertainties=[])