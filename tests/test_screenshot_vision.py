"""Tests for screenshot reading. None of these tests calls Gemini."""
import pytest

from backend.agents import screenshot_agent


def test_detect_mime_recognises_png_jpeg_webp_and_rejects_others():
    assert screenshot_agent.detect_mime(b"\x89PNG\r\n\x1a\n rest") == "image/png"
    assert screenshot_agent.detect_mime(b"\xff\xd8\xff\xe0 rest") == "image/jpeg"
    assert screenshot_agent.detect_mime(b"RIFF\x00\x00\x00\x00WEBPrest") == "image/webp"
    assert screenshot_agent.detect_mime(b"<html>not an image</html>") is None


def test_parse_keeps_valid_items_and_fixes_bad_labels():
    reply = '{"items": [{"text": "Login button", "label": "observed"}, {"text": "Likely checkout", "label": "guess"}, {"text": "", "label": "observed"}]}'
    items = screenshot_agent.parse_vision_reply(reply, "screenshot 1")
    assert [item["text"] for item in items] == ["Login button", "Likely checkout"]
    assert items[0]["label"] == "observed"
    assert items[1]["label"] == "unknown"
    assert items[0]["source"] == "screenshot 1"


def test_parse_rejects_non_json_reply():
    with pytest.raises(ValueError):
        screenshot_agent.parse_vision_reply("Sorry, I cannot read this.", "screenshot 1")


def test_bad_images_are_skipped_without_calling_gemini(monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("Gemini must not be called when no image is valid.")

    monkeypatch.setattr(screenshot_agent.genai, "Client", fail_if_called)
    too_big = b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024 + 1)
    items, problems = screenshot_agent.describe_screenshots([
        ("big.png", too_big),
        ("notes.txt", b"plain text"),
    ])
    assert items == []
    assert len(problems) == 2
    assert "larger than 5 MB" in problems[0]
    assert "not a PNG, JPEG or WebP" in problems[1]


def test_more_than_ten_screenshots_is_refused():
    images = [("a.png", b"\x89PNG\r\n\x1a\n")] * 11
    with pytest.raises(ValueError):
        screenshot_agent.describe_screenshots(images)