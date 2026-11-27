
import pytest
from pydantic import ValidationError

from backend.schemas.application import (
    ApplicationModel,
    ClaimType,
    Component,
    ComponentRelationship,
    Evidence,
    EvidenceSourceType,
    Feature,
)


def make_evidence(evidence_id="ev1"):
    return Evidence(
        evidence_id=evidence_id,
        source_type=EvidenceSourceType.SCREENSHOT,
        description="Screenshot shows a cart screen",
    )


def make_feature(feature_id="feat1", evidence_ids=None):
    return Feature(
        feature_id=feature_id,
        name="Shopping cart",
        description="Users can view selected items",
        claim_type=ClaimType.OBSERVED,
        evidence_ids=evidence_ids if evidence_ids is not None else [],
    )


def make_component(component_id="comp1", evidence_ids=None):
    return Component(
        component_id=component_id,
        name="Cart Service",
        evidence_ids=evidence_ids if evidence_ids is not None else [],
    )


def make_relationship(source_id="comp1", target_id="comp2"):
    return ComponentRelationship(
        source_id=source_id,
        target_id=target_id,
        relationship_type="calls",
    )


def test_valid_evidence_reference_is_accepted():
    app = ApplicationModel(
        app_name="Food Delivery App",
        features=[make_feature(evidence_ids=["ev1"])],
        evidence=[make_evidence()],
    )

    assert app.app_name == "Food Delivery App"


def test_unknown_evidence_reference_is_rejected():
    with pytest.raises(ValidationError, match="unknown evidence ID"):
        ApplicationModel(
            app_name="Food Delivery App",
            features=[make_feature(evidence_ids=["ev999"])],
            evidence=[make_evidence()],
        )


def test_duplicate_evidence_ids_are_rejected():
    with pytest.raises(
        ValidationError, match="Evidence IDs must be unique"
    ):
        ApplicationModel(
            app_name="Food Delivery App",
            evidence=[make_evidence(), make_evidence()],
        )


def test_duplicate_feature_ids_are_rejected():
    with pytest.raises(
        ValidationError, match="Feature IDs must be unique"
    ):
        ApplicationModel(
            app_name="Food Delivery App",
            features=[
                make_feature(),
                make_feature(),
            ],
        )


def test_component_evidence_reference_is_rejected_when_unknown():
    with pytest.raises(ValidationError, match="unknown evidence ID"):
        ApplicationModel(
            app_name="Food Delivery App",
            components=[make_component(evidence_ids=["ev999"])],
        )


def test_duplicate_component_ids_are_rejected():
    with pytest.raises(
        ValidationError, match="Component IDs must be unique"
    ):
        ApplicationModel(
            app_name="Food Delivery App",
            components=[
                make_component(),
                make_component(),
            ],
        )


def test_valid_component_relationship_is_accepted():
    app = ApplicationModel(
        app_name="Food Delivery App",
        components=[
            make_component("comp1"),
            make_component("comp2"),
        ],
        relationships=[make_relationship()],
    )

    assert len(app.relationships) == 1


def test_unknown_relationship_source_is_rejected():
    with pytest.raises(
        ValidationError, match="unknown source component"
    ):
        ApplicationModel(
            app_name="Food Delivery App",
            components=[make_component("comp2")],
            relationships=[
                make_relationship(
                    source_id="missing",
                    target_id="comp2",
                )
            ],
        )


def test_unknown_relationship_target_is_rejected():
    with pytest.raises(
        ValidationError, match="unknown target component"
    ):
        ApplicationModel(
            app_name="Food Delivery App",
            components=[make_component("comp1")],
            relationships=[
                make_relationship(
                    source_id="comp1",
                    target_id="missing",
                )
            ],
        )


def test_empty_application_name_is_rejected():
    with pytest.raises(ValidationError):
        ApplicationModel(app_name="   ")


def test_empty_component_name_is_rejected():
    with pytest.raises(ValidationError):
        Component(component_id="comp1", name="   ")


def test_empty_feature_name_is_rejected():
    with pytest.raises(ValidationError):
        Feature(
            feature_id="feat1",
            name="",
            description="A valid description",
            claim_type=ClaimType.OBSERVED,
        )
        # This helper uses a valid name. The explicit invalid case
        # is tested below.


def test_whitespace_only_feature_name_is_rejected():
    with pytest.raises(ValidationError):
        Feature(
            feature_id="feat1",
            name="   ",
            description="A valid description",
            claim_type=ClaimType.OBSERVED,
        )


def test_empty_collections_are_allowed():
    app = ApplicationModel(app_name="Simple App")

    assert app.features == []
    assert app.components == []
    assert app.evidence == []
    assert app.relationships == []






