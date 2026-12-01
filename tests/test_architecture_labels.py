"""Offline tests for the architecture label and source rules in the student report. No AI or network calls."""
from backend.agents.report import _cited_sources, _model_label


def test_model_label_keeps_known_labels_and_marks_recommendations():
    assert _model_label({"claim_type": "observed"}) == "observed"
    assert _model_label({"claim_type": "inferred"}) == "inferred"
    assert _model_label({"claim_type": "unknown"}) == "unknown"
    assert _model_label({"claim_type": "recommended"}) == "recommended (not from the source)"


def test_model_label_defaults_to_inferred_for_missing_or_unknown_labels():
    assert _model_label({}) == "inferred"
    assert _model_label({"claim_type": "guess"}) == "inferred"


def test_cited_sources_uses_only_the_items_own_evidence():
    lookup = {
        "ev_repo_1": "https://github.com/x/y/blob/main/README.md",
        "ev_website_1": "https://example.com",
    }
    item = {"evidence_ids": ["ev_repo_1"]}
    assert _cited_sources(item, lookup, "all sources") == "https://github.com/x/y/blob/main/README.md"


def test_cited_sources_falls_back_when_no_evidence_matches():
    lookup = {"ev_repo_1": "https://github.com/x/y/blob/main/README.md"}
    assert _cited_sources({}, lookup, "all sources") == "all sources"
    assert _cited_sources({"evidence_ids": ["missing"]}, lookup, "all sources") == "all sources"