"""Checks that the response keeps journeys, screenshots and diagrams, and that the report uses them.

None of these tests calls Gemini or the database.
"""
import json

from backend.agents import report
from backend.schemas.agent import AgentAnalysisResponse


def _payload(**extra):
    base = {
        "app_name": "Demo",
        "status": "complete",
        "provider": {"name": "gemini", "model": "test-model"},
        "trace": [{"step": "users_journeys_analyst", "status": "done", "detail": "1 business rule"}],
        "validation": {"passed": True, "checks_run": 0, "problems": []},
    }
    base.update(extra)
    return base


JOURNEYS = {
    "status": "done",
    "items": [
        {"kind": "business_rule", "text": "Orders over 100 get free delivery", "label": "observed", "source": "https://example.com"}
    ],
}


def test_response_keeps_journeys_screenshots_and_diagrams():
    response = AgentAnalysisResponse(**_payload(
        journeys=JOURNEYS,
        screenshots={"status": "done", "items": []},
        diagrams={"status": "done", "items": []},
    ))
    dumped = response.model_dump()
    assert dumped["journeys"]["items"][0]["text"] == "Orders over 100 get free delivery"
    assert dumped["screenshots"]["status"] == "done"
    assert dumped["diagrams"]["status"] == "done"


def test_business_rule_survives_saving_and_appears_in_section_4():
    saved = AgentAnalysisResponse(**_payload(journeys=JOURNEYS)).model_dump_json()
    markdown = report.build_markdown_report(json.loads(saved))
    section_4 = markdown.split("## 4. Business rules")[1].split("## 5.")[0]
    assert "Orders over 100 get free delivery" in section_4


def test_drawn_state_diagram_goes_to_section_9():
    payload = _payload(diagrams={"status": "done", "items": [{
        "kind": "state",
        "title": "Run states",
        "mermaid": "stateDiagram-v2\n  [*] --> Started",
        "label": "inferred",
        "note": "Check it.",
    }]})
    markdown = report.build_markdown_report(payload)
    section_9 = markdown.split("## 9. Request and data flow")[1].split("## 10.")[0]
    assert "Run states" in section_9
    assert "stateDiagram-v2" in section_9


def test_screenshot_items_appear_in_section_2_with_their_label():
    payload = _payload(screenshots={"status": "done", "count": 1, "problems": [], "items": [
        {"text": "Login button", "label": "observed", "source": "screenshot 1"}
    ]})
    markdown = report.build_markdown_report(payload)
    section_2 = markdown.split("## 2. Feature list")[1].split("## 3.")[0]
    assert "Login button" in section_2
    assert "source: screenshot 1" in section_2