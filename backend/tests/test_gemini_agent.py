"""Gemini orchestrator tests — pipeline flow with mocked external calls."""

from __future__ import annotations

import pytest

from app.services import gemini_agent
from app.services.gemini_agent import (
    _render_template_report,
    run_pipeline,
)
from app.services import resume_parser


pytestmark = pytest.mark.asyncio


async def test_run_pipeline_end_to_end_no_key(sample_pdf_bytes, monkeypatch):
    monkeypatch.setattr(gemini_agent.settings, "gemini_api_key", "")
    monkeypatch.setattr(resume_parser.settings, "gemini_api_key", "")

    report = await run_pipeline(sample_pdf_bytes, filename="resume.pdf")

    assert report.session_id
    assert report.status == "complete"
    assert report.markdown.startswith("# Career Intelligence Report")
    assert report.analysis.ats_result.top_matches
    assert 0 <= report.analysis.career_score.total <= 1000
    assert 0.0 <= report.analysis.displacement_risk.score <= 100.0


async def test_run_pipeline_uses_gemini_when_available(sample_pdf_bytes, monkeypatch):
    # Force the gemini path on for the orchestrator, and stub out the parser's LLM call.
    monkeypatch.setattr(gemini_agent, "_gemini_available", lambda: True)
    monkeypatch.setattr(resume_parser, "_gemini_structure", lambda _t: None)
    monkeypatch.setattr(gemini_agent, "_gemini_report", lambda *a, **kw: "# LLM Report\n\nFrom Gemini.")

    report = await run_pipeline(sample_pdf_bytes)
    assert "LLM Report" in report.markdown


async def test_run_pipeline_falls_back_when_gemini_report_fails(sample_pdf_bytes, monkeypatch):
    monkeypatch.setattr(gemini_agent, "_gemini_available", lambda: True)
    monkeypatch.setattr(resume_parser, "_gemini_structure", lambda _t: None)
    monkeypatch.setattr(gemini_agent, "_gemini_report", lambda *a, **kw: None)

    report = await run_pipeline(sample_pdf_bytes)
    assert report.markdown.startswith("# Career Intelligence Report")


async def test_template_report_includes_key_sections(parsed_resume_full):
    from app.models.analysis import ATSResult, CareerScore, DisplacementRisk, JobMatch, ReskillingPlan

    ats = ATSResult(
        session_id="s",
        top_matches=[JobMatch(job_title="X", company="Y", match_score=80.0)],
        overall_ats_score=80.0,
    )
    score = CareerScore(total=720, breakdown={"ats_alignment": 200}, percentile=70.0, grade="B", label="Mid-Senior")
    risk = DisplacementRisk(score=30, risk_level="Low", top_automation_threats=["a"], protective_skills=["b"], timeline_years=5)
    plan = ReskillingPlan(top_skills_to_learn=["LLMs"], estimated_score_improvement=120, ninety_day_plan=["Week 1: study"])

    md = _render_template_report(parsed_resume_full, ats, score, risk, plan)
    assert "Career Intelligence Report" in md
    assert "Career Score Breakdown" in md
    assert "ATS Job Matching" in md
    assert "AI Displacement Risk" in md
    assert "Reskilling Plan" in md
    assert "90-Day Plan" in md


async def test_pipeline_persists_to_storage(sample_pdf_bytes, monkeypatch):
    monkeypatch.setattr(gemini_agent.settings, "gemini_api_key", "")
    monkeypatch.setattr(resume_parser.settings, "gemini_api_key", "")

    report = await run_pipeline(sample_pdf_bytes)

    from app.database import get_collection
    stored = await get_collection("reports").find_one({"session_id": report.session_id})
    assert stored is not None
    assert stored.get("markdown")


async def test_pipeline_handles_empty_pdf(monkeypatch):
    monkeypatch.setattr(gemini_agent.settings, "gemini_api_key", "")
    monkeypatch.setattr(resume_parser.settings, "gemini_api_key", "")

    # Empty PDF bytes — parser returns empty ParsedResume but pipeline must not crash.
    import fitz
    doc = fitz.open()
    doc.new_page()
    empty_pdf = doc.tobytes()
    doc.close()

    report = await run_pipeline(empty_pdf)
    assert report.status == "complete"
