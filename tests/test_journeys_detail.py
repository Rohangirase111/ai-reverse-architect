from backend.agents.journeys_agent import PROMPT, _detail


def test_detail_says_no_source_text_was_available():
    text = _detail(0, 0, 0, 0, has_text=False)
    assert "No source text was available" in text


def test_detail_says_nothing_was_stated_when_text_was_read_but_empty():
    text = _detail(0, 0, 0, 0, has_text=True)
    assert "did not state any user, journey or business rule" in text


def test_detail_keeps_counts_when_items_were_found():
    text = _detail(1, 2, 3, 0, has_text=True)
    assert text.startswith("1 user(s), 2 journey(s) and 3 business rule(s) found.")
    assert "did not state" not in text


def test_prompt_allows_clearly_described_rules_as_inferred():
    assert 'Give it claim_type "inferred"' in PROMPT