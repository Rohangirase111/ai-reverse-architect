from enum import Enum
from typing import Optional
from backend.schemas.reconciliation import ReconciliationReport
from pydantic import (
    BaseModel,
    Field,
    field_validator,
    model_validator,
)


def require_non_empty_text(value: str) -> str:
    if not value.strip():
        raise ValueError("Text must not be empty or whitespace-only.")
    return value.strip()


# Keys that usually hold the sentence when the model returns an object.
UNCERTAINTY_TEXT_KEYS = (
    "text",
    "description",
    "statement",
    "uncertainty",
    "question",
    "reason",
    "note",
    "message",
)


def uncertainty_to_sentence(item) -> str:
    """Turn one uncertainty into plain text.

    The model sometimes returns an object such as
    {"text": "...", "label": "unknown"} instead of a string.
    This keeps the sentence and drops the extra fields.
    Empty items return an empty string, and the caller drops them.
    """
    if item is None:
        return ""
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, dict):
        for key in UNCERTAINTY_TEXT_KEYS:
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        parts = [
            value.strip()
            for key, value in item.items()
            if key not in ("label", "source")
            and isinstance(value, str)
            and value.strip()
        ]
        return " ".join(parts)
    return str(item).strip()


class EvidenceSourceType(str, Enum):
    SCREENSHOT = "screenshot"
    DESCRIPTION = "description"
    REPOSITORY = "repository"
    WEBSITE = "website"
    FIGMA = "figma"
    API_SPECIFICATION = "api_specification"
    OTHER = "other"


class ClaimType(str, Enum):
    OBSERVED = "observed"
    INFERRED = "inferred"
    RECOMMENDED = "recommended"
    UNKNOWN = "unknown"


class Evidence(BaseModel):
    evidence_id: str
    source_type: EvidenceSourceType
    description: str
    source_reference: Optional[str] = None

    @field_validator("evidence_id", "description")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return require_non_empty_text(value)


class Feature(BaseModel):
    feature_id: str
    name: str
    description: str
    claim_type: ClaimType
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: Optional[float] = Field(default=None, ge=0, le=1)

    @field_validator("feature_id", "name", "description")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return require_non_empty_text(value)


class Component(BaseModel):
    component_id: str
    name: str
    description: Optional[str] = None
    component_type: Optional[str] = None
    evidence_ids: list[str] = Field(default_factory=list)

    @field_validator("component_id", "name")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return require_non_empty_text(value)


class ComponentRelationship(BaseModel):
    source_id: str
    target_id: str
    relationship_type: str
    description: Optional[str] = None

    @field_validator("source_id", "target_id", "relationship_type")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return require_non_empty_text(value)


# --------------------------------------------------
# BATCH 2: EVIDENCE INTELLIGENCE MODELS
# --------------------------------------------------


class Screen(BaseModel):
    screen_id: str
    name: str
    purpose: Optional[str] = None
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: Optional[float] = Field(default=None, ge=0, le=1)

    @field_validator("screen_id", "name")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return require_non_empty_text(value)


class UserRole(BaseModel):
    role_id: str
    name: str
    description: Optional[str] = None
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: Optional[float] = Field(default=None, ge=0, le=1)

    @field_validator("role_id", "name")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return require_non_empty_text(value)


class WorkflowStep(BaseModel):
    step_id: str
    order: int = Field(ge=1)
    action: str
    screen_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)

    @field_validator("step_id", "action")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return require_non_empty_text(value)


class Workflow(BaseModel):
    workflow_id: str
    name: str
    description: Optional[str] = None
    actor_role_ids: list[str] = Field(default_factory=list)
    steps: list[WorkflowStep] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: Optional[float] = Field(default=None, ge=0, le=1)

    # The model sometimes leaves out step numbers and step IDs.
    # Fill them from the position in the list so the strict check passes.
    @field_validator("steps", mode="before")
    @classmethod
    def fill_missing_step_fields(cls, value, info):
        if not isinstance(value, list):
            return value
        filled = []
        for index, step in enumerate(value, start=1):
            if isinstance(step, dict):
                step = dict(step)
                if step.get("order") in (None, ""):
                    step["order"] = index
                if not step.get("step_id"):
                    workflow_id = info.data.get("workflow_id", "workflow")
                    step["step_id"] = f"{workflow_id}_step_{index}"
            filled.append(step)
        return filled

    @field_validator("workflow_id", "name")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return require_non_empty_text(value)


class DataEntity(BaseModel):
    entity_id: str
    name: str
    description: Optional[str] = None
    attributes: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: Optional[float] = Field(default=None, ge=0, le=1)

    @field_validator("entity_id", "name")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return require_non_empty_text(value)


class DataRelationship(BaseModel):
    source_entity_id: str
    target_entity_id: str
    relationship_type: str
    description: Optional[str] = None
    evidence_ids: list[str] = Field(default_factory=list)

    @field_validator(
        "source_entity_id",
        "target_entity_id",
        "relationship_type",
    )
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return require_non_empty_text(value)


# --------------------------------------------------
# CANONICAL APPLICATION MODEL
# --------------------------------------------------


class ApplicationModel(BaseModel):
    app_name: str
    purpose: Optional[str] = None
    technologies: list[str] = Field(default_factory=list)
    features: list[Feature] = Field(default_factory=list)
    components: list[Component] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    relationships: list[ComponentRelationship] = Field(
        default_factory=list
    )
    uncertainties: list[str] = Field(default_factory=list)

    # Batch 2 collections
    screens: list[Screen] = Field(default_factory=list)
    user_roles: list[UserRole] = Field(default_factory=list)
    workflows: list[Workflow] = Field(default_factory=list)
    data_entities: list[DataEntity] = Field(default_factory=list)
    data_relationships: list[DataRelationship] = Field(
        default_factory=list
    )

    # Batch 3: Evidence reconciliation
    reconciliation: Optional[ReconciliationReport] = None

    # Backward compatibility for older AI responses
    @field_validator("features", mode="before")
    @classmethod
    def convert_legacy_features(cls, value):
        if not isinstance(value, list):
            return value

        converted_features = []
        for index, feature in enumerate(value, start=1):
            if isinstance(feature, str):
                name = require_non_empty_text(feature)
                converted_features.append({
                    "feature_id": f"feature_{index}",
                    "name": name,
                    "description": name,
                    "claim_type": ClaimType.UNKNOWN,
                    "evidence_ids": [],
                    "confidence": None,
                })
            else:
                converted_features.append(feature)

        return converted_features

    # The model sometimes returns uncertainties as objects.
    # Turn each one into a plain sentence before the strict check.
    @field_validator("uncertainties", mode="before")
    @classmethod
    def convert_uncertainties_to_text(cls, value):
        if isinstance(value, (str, dict)):
            value = [value]
        if not isinstance(value, list):
            return value

        sentences = []
        for item in value:
            sentence = uncertainty_to_sentence(item)
            if sentence:
                sentences.append(sentence)
        return sentences

    @field_validator("app_name")
    @classmethod
    def validate_app_name(cls, value: str) -> str:
        return require_non_empty_text(value)

    @model_validator(mode="after")
    def validate_evidence_references(self):
        available_evidence_ids = {
            item.evidence_id for item in self.evidence
        }

        evidence_collections = [
            self.features,
            self.components,
            self.screens,
            self.user_roles,
            self.workflows,
            self.data_entities,
            self.data_relationships,
        ]

        for collection in evidence_collections:
            for item in collection:
                for evidence_id in item.evidence_ids:
                    if evidence_id not in available_evidence_ids:
                        raise ValueError(
                            f"unknown evidence ID '{evidence_id}'."
                        )

        for workflow in self.workflows:
            for step in workflow.steps:
                for evidence_id in step.evidence_ids:
                    if evidence_id not in available_evidence_ids:
                        raise ValueError(
                            f"unknown evidence ID '{evidence_id}'."
                        )

        return self

    @model_validator(mode="after")
    def validate_unique_ids(self):
        id_collections = {
            "Evidence": [
                item.evidence_id for item in self.evidence
            ],
            "Feature": [
                item.feature_id for item in self.features
            ],
            "Component": [
                item.component_id for item in self.components
            ],
            "Screen": [
                item.screen_id for item in self.screens
            ],
            "User role": [
                item.role_id for item in self.user_roles
            ],
            "Workflow": [
                item.workflow_id for item in self.workflows
            ],
            "Data entity": [
                item.entity_id for item in self.data_entities
            ],
            "Workflow step": [
                step.step_id
                for workflow in self.workflows
                for step in workflow.steps
            ],
        }

        for label, identifiers in id_collections.items():
            if len(identifiers) != len(set(identifiers)):
                raise ValueError(
                    f"{label} IDs must be unique."
                )

        return self

    @model_validator(mode="after")
    def validate_component_relationships(self):
        available_component_ids = {
            component.component_id for component in self.components
        }

        for relationship in self.relationships:
            if relationship.source_id not in available_component_ids:
                raise ValueError(
                    "Relationship references unknown source component "
                    f"'{relationship.source_id}'."
                )
            if relationship.target_id not in available_component_ids:
                raise ValueError(
                    "Relationship references unknown target component "
                    f"'{relationship.target_id}'."
                )

        return self

    @model_validator(mode="after")
    def validate_workflow_references(self):
        available_screen_ids = {
            screen.screen_id for screen in self.screens
        }
        available_role_ids = {
            role.role_id for role in self.user_roles
        }

        for workflow in self.workflows:
            for role_id in workflow.actor_role_ids:
                if role_id not in available_role_ids:
                    raise ValueError(
                        f"Workflow references unknown user role '{role_id}'."
                    )
            for step in workflow.steps:
                for screen_id in step.screen_ids:
                    if screen_id not in available_screen_ids:
                        raise ValueError(
                            "Workflow step references unknown screen "
                            f"'{screen_id}'."
                        )

        return self

    @model_validator(mode="after")
    def validate_data_relationships(self):
        available_entity_ids = {
            entity.entity_id for entity in self.data_entities
        }

        for relationship in self.data_relationships:
            if relationship.source_entity_id not in available_entity_ids:
                raise ValueError(
                    "Data relationship references unknown source entity "
                    f"'{relationship.source_entity_id}'."
                )
            if relationship.target_entity_id not in available_entity_ids:
                raise ValueError(
                    "Data relationship references unknown target entity "
                    f"'{relationship.target_entity_id}'."
                )

        return self