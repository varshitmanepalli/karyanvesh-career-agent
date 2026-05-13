"""Resume parser tests."""

from __future__ import annotations

import pytest

from app.services import resume_parser
from app.services.resume_parser import (
    extract_text_from_pdf,
    fallback_parse,
    parse_resume,
)


def test_extract_text_from_pdf(sample_pdf_bytes):
    text = extract_text_from_pdf(sample_pdf_bytes)
    assert "Jane Doe" in text
    assert "jane.doe@example.com" in text


def test_extract_text_from_empty_bytes():
    assert extract_text_from_pdf(b"") == ""


def test_fallback_parse_extracts_basic_fields(sample_resume_text):
    parsed = fallback_parse(sample_resume_text)
    assert parsed.name == "Jane Doe"
    assert parsed.email == "jane.doe@example.com"
    assert parsed.years_of_experience == 8
    assert "Python" in parsed.skills
    assert "FastAPI" in parsed.skills
    assert "Kubernetes" in parsed.skills
    assert "Senior Software Engineer" in parsed.current_title or "Software Engineer" in parsed.current_title


def test_fallback_parse_handles_empty_text():
    parsed = fallback_parse("")
    assert parsed.name == ""
    assert parsed.email == ""
    assert parsed.skills == []


def test_parse_resume_uses_fallback_when_no_api_key(sample_pdf_bytes, monkeypatch):
    monkeypatch.setattr(resume_parser.settings, "gemini_api_key", "")
    parsed = parse_resume(sample_pdf_bytes)
    assert parsed.email == "jane.doe@example.com"
    assert "Python" in parsed.skills


def test_parse_resume_uses_gemini_when_available(sample_pdf_bytes, monkeypatch):
    monkeypatch.setattr(resume_parser.settings, "gemini_api_key", "fake-key")

    structured = resume_parser.ParsedResume(
        name="Gemini Jane",
        email="gj@example.com",
        skills=["Python", "Gemini"],
        years_of_experience=10,
        raw_text="x",
    )

    def fake_gemini_structure(_text: str):
        return structured

    monkeypatch.setattr(resume_parser, "_gemini_structure", fake_gemini_structure)

    parsed = parse_resume(sample_pdf_bytes)
    assert parsed.name == "Gemini Jane"
    assert parsed.years_of_experience == 10


def test_parse_resume_falls_back_on_gemini_failure(sample_pdf_bytes, monkeypatch):
    monkeypatch.setattr(resume_parser.settings, "gemini_api_key", "fake-key")
    monkeypatch.setattr(resume_parser, "_gemini_structure", lambda _t: None)
    parsed = parse_resume(sample_pdf_bytes)
    # Should fall back to deterministic parse.
    assert parsed.email == "jane.doe@example.com"


def test_extract_json_recovers_from_fences():
    blob = "```json\n{\"a\": 1}\n```"
    out = resume_parser._extract_json(blob)
    assert out == {"a": 1}
