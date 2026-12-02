"""Reads the dependency list from requirements.txt or pyproject.toml text that the repository step already read.

No AI is used here. Each entry is copied from the file, so each one is labelled observed.
"""
import re

from backend.agents.common import list_of_dicts


MAX_DEPENDENCIES = 40

# A requirement line starts with a package name, then optionally [extras] and a version rule.
# Lines such as "File: requirements.txt" do not match, so they are skipped.
REQUIREMENT_LINE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*(\[[^\]]*\])?\s*([<>=!~].*)?$")

# The dependencies = [ ... ] list in pyproject.toml, from its first line to the closing bracket on its own line.
PYPROJECT_LIST = re.compile(r"(?ms)^dependencies\s*=\s*\[(.*?)^\s*\]")

QUOTED_TEXT = re.compile(r'"([^"\n]+)"')


def _requirement_lines(text: str) -> list[str]:
    found = []
    for raw in text.splitlines():
        line = raw.split(" #", 1)[0].strip()
        if not line or line.startswith(("#", "-")):
            continue
        if REQUIREMENT_LINE.match(line):
            found.append(line)
    return found


def _pyproject_lines(text: str) -> list[str]:
    match = PYPROJECT_LIST.search(text)
    if not match:
        return []
    return [item.strip() for item in QUOTED_TEXT.findall(match.group(1)) if item.strip()]


def read_dependencies(repository: dict) -> list[dict]:
    """Returns up to MAX_DEPENDENCIES items, each with text, label and source."""
    items: list[dict] = []
    seen: set[str] = set()
    for evidence in list_of_dicts(repository.get("evidence")):
        reference = str(evidence.get("source_reference", "")).strip()
        file_name = reference.replace("\\", "/").rsplit("/", 1)[-1].lower()
        description = str(evidence.get("description", ""))
        if file_name == "requirements.txt":
            lines = _requirement_lines(description)
        elif file_name == "pyproject.toml":
            lines = _pyproject_lines(description)
        else:
            continue
        for text in lines:
            if text in seen or len(items) >= MAX_DEPENDENCIES:
                continue
            seen.add(text)
            items.append({"text": text, "label": "observed", "source": reference})
    return items