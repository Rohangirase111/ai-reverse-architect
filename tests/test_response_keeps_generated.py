from backend.schemas.agent import AgentAnalysisResponse


def test_response_keeps_generated_sections():
    response = AgentAnalysisResponse(
        app_name="Example",
        status="complete",
        provider={"name": "gemini", "model": "example-model"},
        trace=[],
        generated={"sequence": {"mermaid": "sequenceDiagram"}, "api_endpoints": {"items": []}},
    )
    dumped = response.model_dump()
    assert dumped["generated"]["sequence"]["mermaid"] == "sequenceDiagram"
    assert "api_endpoints" in dumped["generated"]


def test_response_without_generated_still_works():
    response = AgentAnalysisResponse(
        app_name="Example",
        status="complete",
        provider={"name": "gemini", "model": "example-model"},
        trace=[],
    )
    assert response.generated is None