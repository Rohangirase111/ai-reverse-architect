"""Request and response shapes for the multi-agent analysis."""

from typing import Any

from pydantic import BaseModel, Field, model_validator


class AgentAnalysisRequest(BaseModel):
    app_name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=5000)
    website_url: str | None = Field(default=None, max_length=2000)
    repo_url: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def require_one_source(self) -> "AgentAnalysisRequest":
        self.website_url = (self.website_url or "").strip() or None
        self.repo_url = (self.repo_url or "").strip() or None
        if not self.website_url and not self.repo_url:
            raise ValueError("Give a website URL, a GitHub repository URL, or both.")
        return self


class AgentTraceItem(BaseModel):
    step: str
    status: str
    detail: str


class AgentAnalysisResponse(BaseModel):
    app_name: str
    status: str
    provider: dict[str, str]
    trace: list[AgentTraceItem]

    # Each section keeps the JSON that its agent produced.
    website: dict[str, Any] | None = None
    repository: dict[str, Any] | None = None
    analysis: dict[str, Any] | None = None
    # Users, journeys and business rules. Without this field the value was dropped before saving.
    journeys: dict[str, Any] | None = None
    system_flow: dict[str, Any] | None = None
    security: dict[str, Any] | None = None
    validation: dict[str, Any] | None = None
    # Added after the graph: screenshot readings and drawn diagrams. None when not requested.
    screenshots: dict[str, Any] | None = None
    diagrams: dict[str, Any] | None = None
    # Dependency lines copied from requirements.txt or pyproject.toml. Without this field they were dropped.
    dependencies: list[dict[str, str]] = Field(default_factory=list)
    # Sections built from the run trace and the files that were read (sequence, state, tables, endpoints, build guide).
    # Without this field the route built them and then dropped them.
    generated: dict[str, Any] | None = None