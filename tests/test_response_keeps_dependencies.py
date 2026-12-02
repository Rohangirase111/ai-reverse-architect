"""The response model must keep the dependency list. Without the field, Pydantic silently drops it."""
from backend.schemas.agent import AgentAnalysisResponse


def _response(**extra):
    return AgentAnalysisResponse(
        app_name="Loan Approval Demo",
        status="complete",
        provider={"name": "gemini", "model": "gemini-3.5-flash-lite"},
        trace=[],
        **extra,
    )


def test_dependencies_are_kept_in_the_response():
    dependency = {"text": "scikit-learn", "label": "observed", "source": "requirements.txt"}
    response = _response(dependencies=[dependency])
    assert response.model_dump()["dependencies"] == [dependency]
    assert "scikit-learn" in response.model_dump_json()


def test_dependencies_default_to_an_empty_list():
    assert _response().model_dump()["dependencies"] == []