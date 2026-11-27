"""Contract tests between the backend and the frontend.

What these tests check:
- Field names of the backend Pydantic models match the TypeScript types in
  frontend/src/api.ts (for the models listed in MODEL_TO_TS).
- Nullability matches (Optional / None in Python, null in TypeScript).
- Enum and Literal values match the TypeScript string unions.
- Every URL the frontend calls exists in the FastAPI app.
- Upload form field names match the backend upload schema.

What these tests do NOT check:
- Full type equality (for example array depth or number vs float details).
- That the UI renders the data correctly.
- Inline TypeScript types (ApplicationModel.relationships and user_roles);
  only their top-level names are checked.
- The parser reads api.ts as text, so large formatting changes may need
  the parser updated.
"""

import re
from enum import Enum
from pathlib import Path
from typing import Literal, get_args, get_origin

import pytest

from backend.main import app
from backend.schemas.analysis import AnalysisResponse
from backend.schemas.application import (
    ApplicationModel,
    Component,
    DataEntity,
    DataRelationship,
    Evidence,
    Feature,
    Screen,
    Workflow,
    WorkflowStep,
)
from backend.schemas.evidence_intake import EvidenceIntakeResponse
from backend.schemas.reconciliation import (
    Contradiction,
    EvidenceClaim,
    ReconciliationReport,
    UnresolvedQuestion,
)

ROOT = Path(__file__).resolve().parents[1]
API_TS = ROOT / "frontend" / "src" / "api.ts"
TS_TEXT = API_TS.read_text(encoding="utf-8")

# Backend model -> TypeScript type name in api.ts
MODEL_TO_TS = {
    Evidence: "EvidenceRecord",
    Feature: "ApplicationFeature",
    Component: "ApplicationComponent",
    Screen: "ApplicationScreen",
    WorkflowStep: "ApplicationWorkflowStep",
    Workflow: "ApplicationWorkflow",
    DataEntity: "ApplicationDataEntity",
    DataRelationship: "ApplicationDataRelationship",
    ApplicationModel: "ApplicationModel",
    EvidenceClaim: "EvidenceClaim",
    Contradiction: "Contradiction",
    UnresolvedQuestion: "UnresolvedQuestion",
    ReconciliationReport: "ReconciliationReport",
    EvidenceIntakeResponse: "EvidenceUploadResponse",
    AnalysisResponse: "AnalysisApiResponse",
}
MODEL_PAIRS = list(MODEL_TO_TS.items())

# Matches top-level fields only (exactly two leading spaces).
FIELD_RE = re.compile(r"^  (\w+)\??:([^;\n]*)", re.MULTILINE)


def ts_block(type_name):
    """Return the body of a top-level `export type Name = { ... };`."""
    pattern = "export type " + type_name + r" = \{(.*?)\n\};"
    match = re.search(pattern, TS_TEXT, re.DOTALL)
    assert match, f"api.ts has no top-level type {type_name}"
    return match.group(1)


def ts_fields(type_name):
    """Return {field_name: type_text} for a top-level TypeScript type."""
    fields = {}
    for match in FIELD_RE.finditer(ts_block(type_name)):
        fields[match.group(1)] = match.group(2).strip()
    assert fields, f"no fields parsed for {type_name}"
    return fields


def ts_nullable(type_text):
    return re.search(r"\bnull\b", type_text) is not None


def ts_choices(type_text):
    """Return the set of string values in a TS union, or None if not a union."""
    if '"' not in type_text:
        # Named alias such as EvidenceSourceType: read its definition.
        alias = re.search(
            r"export type " + re.escape(type_text) + r"\s*=([^;]*);", TS_TEXT
        )
        if alias is None:
            return None
        type_text = alias.group(1)
    values = set(re.findall(r'"([^"]+)"', type_text))
    return values or None


def py_nullable(annotation):
    return annotation is type(None) or type(None) in get_args(annotation)


def py_choices(annotation):
    """Return allowed values for an Enum or Literal annotation, else None."""
    if (
        get_origin(annotation) is None
        and isinstance(annotation, type)
        and issubclass(annotation, Enum)
    ):
        return {member.value for member in annotation}
    if get_origin(annotation) is Literal:
        return set(get_args(annotation))
    return None


@pytest.mark.parametrize("model, ts_name", MODEL_PAIRS, ids=[ts for _, ts in MODEL_PAIRS])
def test_field_names_match(model, ts_name):
    py_names = set(model.model_fields)
    ts_names = set(ts_fields(ts_name))
    assert py_names == ts_names, (
        f"{ts_name}: only in Python={sorted(py_names - ts_names)}, "
        f"only in TypeScript={sorted(ts_names - py_names)}"
    )


@pytest.mark.parametrize("model, ts_name", MODEL_PAIRS, ids=[ts for _, ts in MODEL_PAIRS])
def test_nullability_matches(model, ts_name):
    ts = ts_fields(ts_name)
    problems = []
    for name, info in model.model_fields.items():
        if name not in ts:
            continue  # reported by test_field_names_match
        py_null = py_nullable(info.annotation)
        ts_null = ts_nullable(ts[name])
        if py_null != ts_null:
            problems.append(f"{name}: python nullable={py_null}, ts nullable={ts_null}")
    assert not problems, f"{ts_name}: " + "; ".join(problems)


@pytest.mark.parametrize("model, ts_name", MODEL_PAIRS, ids=[ts for _, ts in MODEL_PAIRS])
def test_choice_values_match(model, ts_name):
    ts = ts_fields(ts_name)
    problems = []
    for name, info in model.model_fields.items():
        py_values = py_choices(info.annotation)
        if py_values is None or name not in ts:
            continue
        ts_values = ts_choices(ts[name])
        if ts_values != py_values:
            problems.append(
                f"{name}: python={sorted(py_values)}, ts={sorted(ts_values) if ts_values else None}"
            )
    assert not problems, f"{ts_name}: " + "; ".join(problems)


def test_frontend_urls_exist_in_backend():
    urls = set(re.findall(r"\$\{API_BASE_URL\}(/[A-Za-z0-9_/]+)", TS_TEXT))
    assert urls, "no API_BASE_URL paths found in api.ts"
    backend_paths = set(app.openapi()["paths"])
    missing = urls - backend_paths
    assert not missing, f"frontend calls paths the backend does not serve: {sorted(missing)}"


def test_upload_form_fields_match_backend():
    form_fields = set(re.findall(r'formData\.append\("(\w+)"', TS_TEXT))
    schemas = app.openapi()["components"]["schemas"]
    body_names = [name for name in schemas if name.startswith("Body_create_evidence")]
    assert len(body_names) == 1, f"expected one upload body schema, found {body_names}"
    backend_fields = set(schemas[body_names[0]]["properties"])
    assert form_fields == backend_fields, (
        f"frontend form fields={sorted(form_fields)}, backend={sorted(backend_fields)}"
    )