"""Shared state for the LangGraph agent workflow.
Every agent reads this state and returns only the keys it changes.
"""
import operator
from typing import Annotated, TypedDict

# One first run plus one retry. The Architecture Analyst never runs more than this.
MAX_ANALYST_ATTEMPTS = 2

# The only labels allowed on a claim. Each claim must also cite a source.
ALLOWED_LABELS = ("observed", "inferred", "unknown")

# Fixed wording for security items. Set in code, never taken from the model.
SECURITY_LABEL = "potential concern, not verified"


class AgentState(TypedDict, total=False):
    app_name: str
    description: str
    website_url: str | None
    repo_url: str | None
    attempts: int
    website: dict
    repository: dict
    analysis: dict | None
    journeys: dict
    system_flow: dict
    security: dict
    validation: dict
    # Each parallel branch appends its own trace lines. operator.add joins them.
    trace: Annotated[list[dict], operator.add]