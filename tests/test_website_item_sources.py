"""Offline tests for the Website Analysis Agent. No Gemini or network calls."""
import backend.agents.website_agent as website_module


EVIDENCE = {
    "evidence_id": "ev_website_1",
    "source_type": "website",
    "description": "Visible text: shoes",
    "source_reference": "https://example.com",
}


def make_state(url):
    return {"website_url": url, "trace": []}


def test_website_items_cite_the_readable_source(monkeypatch):
    monkeypatch.setattr(website_module, "read_public_page", lambda url: object())
    monkeypatch.setattr(website_module, "page_to_evidence", lambda page: dict(EVIDENCE))
    monkeypatch.setattr(
        website_module,
        "ask_model_json",
        lambda prompt: {
            "overview": "A short page.",
            "items": [{"claim": "The page title is Example Domain.", "label": "observed", "source": "ev_website_1"}],
        },
    )
    result = website_module.website_agent(make_state("https://example.com"))
    items = result["website"]["items"]
    assert len(items) == 1
    assert items[0]["source"] == "https://example.com"
    assert items[0]["label"] == "observed"


def test_no_url_skips_without_calling_the_model(monkeypatch):
    def fail(prompt):
        raise AssertionError("the model should not be called")

    monkeypatch.setattr(website_module, "ask_model_json", fail)
    result = website_module.website_agent(make_state(None))
    assert result["website"]["status"] == "skipped"