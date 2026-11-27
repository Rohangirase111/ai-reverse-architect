"""Small helpers shared by all agents: model calls, JSON checks and trace lines."""

import json
import re

from backend.providers.factory import get_ai_provider


class AgentStepError(Exception):
    """Raised when a model answer cannot be used."""


_CODE_FENCE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL)


def parse_json_object(raw: str) -> dict:
    """Reads a JSON object from a model answer. Removes a ```json fence if the model added one."""
    text = raw.strip()
    fenced = _CODE_FENCE.match(text)
    if fenced:
        text = fenced.group(1)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AgentStepError(f"The AI answer was not valid JSON: {exc.msg}.") from exc
    if not isinstance(data, dict):
        raise AgentStepError("The AI answer must be a JSON object.")
    return data


def ask_model_json(prompt: str) -> dict:
    """Sends one prompt to the configured provider and returns the JSON object it answers with."""
    provider = get_ai_provider()
    return parse_json_object(provider.analyze_text(prompt))


def list_of_dicts(value: object) -> list[dict]:
    """Returns only the dictionary items of a list. Anything else becomes an empty list."""
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def list_of_strings(value: object) -> list[str]:
    """Returns only the text items of a list. Anything else becomes an empty list."""
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def trace_item(step: str, status: str, detail: str) -> dict:
    """One line of the agent trace shown to the user."""
    return {"step": step, "status": status, "detail": detail}