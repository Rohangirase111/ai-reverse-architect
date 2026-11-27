import pytest
from pydantic import ValidationError

from backend.schemas.application import (
    ApplicationModel,
    DataEntity,
    DataRelationship,
    Evidence,
    EvidenceSourceType,
    Screen,
    UserRole,
    Workflow,
    WorkflowStep,
)


def make_evidence():
    return Evidence(
        evidence_id="ev1",
        source_type=EvidenceSourceType.SCREENSHOT,
        description="Screenshot showing the order page",
    )


def test_application_accepts_screens_and_roles():
    app = ApplicationModel(
        app_name="Food Delivery App",
        evidence=[make_evidence()],
        screens=[
            Screen(
                screen_id="screen1",
                name="Order Screen",
                evidence_ids=["ev1"],
            )
        ],
        user_roles=[
            UserRole(
                role_id="role1",
                name="Customer",
                evidence_ids=["ev1"],
            )
        ],
    )

    assert len(app.screens) == 1
    assert len(app.user_roles) == 1


def test_application_accepts_valid_workflow():
    app = ApplicationModel(
        app_name="Food Delivery App",
        evidence=[make_evidence()],
        screens=[
            Screen(
                screen_id="screen1",
                name="Order Screen",
                evidence_ids=["ev1"],
            )
        ],
        user_roles=[
            UserRole(
                role_id="role1",
                name="Customer",
                evidence_ids=["ev1"],
            )
        ],
        workflows=[
            Workflow(
                workflow_id="workflow1",
                name="Place Order",
                actor_role_ids=["role1"],
                evidence_ids=["ev1"],
                steps=[
                    WorkflowStep(
                        step_id="step1",
                        order=1,
                        action="Open the order screen",
                        screen_ids=["screen1"],
                        evidence_ids=["ev1"],
                    )
                ],
            )
        ],
    )

    assert len(app.workflows) == 1
    assert app.workflows[0].steps[0].order == 1


def test_workflow_rejects_unknown_screen():
    with pytest.raises(
        ValidationError,
        match="unknown screen",
    ):
        ApplicationModel(
            app_name="Food Delivery App",
            evidence=[make_evidence()],
            user_roles=[
                UserRole(
                    role_id="role1",
                    name="Customer",
                )
            ],
            workflows=[
                Workflow(
                    workflow_id="workflow1",
                    name="Place Order",
                    actor_role_ids=["role1"],
                    steps=[
                        WorkflowStep(
                            step_id="step1",
                            order=1,
                            action="Open screen",
                            screen_ids=["missing_screen"],
                        )
                    ],
                )
            ],
        )


def test_workflow_rejects_unknown_user_role():
    with pytest.raises(
        ValidationError,
        match="unknown user role",
    ):
        ApplicationModel(
            app_name="Food Delivery App",
            workflows=[
                Workflow(
                    workflow_id="workflow1",
                    name="Place Order",
                    actor_role_ids=["missing_role"],
                )
            ],
        )


def test_data_entities_and_relationships_are_accepted():
    app = ApplicationModel(
        app_name="Food Delivery App",
        evidence=[make_evidence()],
        data_entities=[
            DataEntity(
                entity_id="user1",
                name="User",
                attributes=["name", "email"],
                evidence_ids=["ev1"],
            ),
            DataEntity(
                entity_id="order1",
                name="Order",
                attributes=["order_id", "total"],
                evidence_ids=["ev1"],
            ),
        ],
        data_relationships=[
            DataRelationship(
                source_entity_id="user1",
                target_entity_id="order1",
                relationship_type="one_to_many",
                evidence_ids=["ev1"],
            )
        ],
    )

    assert len(app.data_entities) == 2
    assert len(app.data_relationships) == 1


def test_data_relationship_rejects_unknown_entity():
    with pytest.raises(
        ValidationError,
        match="unknown source entity",
    ):
        ApplicationModel(
            app_name="Food Delivery App",
            data_entities=[
                DataEntity(
                    entity_id="order1",
                    name="Order",
                )
            ],
            data_relationships=[
                DataRelationship(
                    source_entity_id="missing",
                    target_entity_id="order1",
                    relationship_type="one_to_many",
                )
            ],
        )


def test_screen_rejects_unknown_evidence():
    with pytest.raises(
        ValidationError,
        match="unknown evidence ID",
    ):
        ApplicationModel(
            app_name="Food Delivery App",
            screens=[
                Screen(
                    screen_id="screen1",
                    name="Order Screen",
                    evidence_ids=["missing_evidence"],
                )
            ],
        )


def test_duplicate_workflow_step_ids_are_rejected():
    with pytest.raises(
        ValidationError,
        match="Workflow step IDs must be unique",
    ):
        ApplicationModel(
            app_name="Food Delivery App",
            workflows=[
                Workflow(
                    workflow_id="workflow1",
                    name="Place Order",
                    steps=[
                        WorkflowStep(
                            step_id="step1",
                            order=1,
                            action="Open screen",
                        ),
                        WorkflowStep(
                            step_id="step1",
                            order=2,
                            action="Submit order",
                        ),
                    ],
                )
            ],
        )


def test_new_collections_default_to_empty():
    app = ApplicationModel(app_name="Simple App")

    assert app.screens == []
    assert app.user_roles == []
    assert app.workflows == []
    assert app.data_entities == []
    assert app.data_relationships == []