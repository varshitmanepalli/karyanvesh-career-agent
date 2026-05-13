"""ATS service tests."""

from __future__ import annotations

import pytest

from app.models.resume import ParsedResume
from app.services.ats_service import run_ats_matching


def test_run_ats_matching_returns_top_5(parsed_resume_full):
    result = run_ats_matching(parsed_resume_full)
    assert len(result.top_matches) == 5
    # Sorted descending by score.
    scores = [m.match_score for m in result.top_matches]
    assert scores == sorted(scores, reverse=True)


def test_overall_ats_score_in_range(parsed_resume_full):
    result = run_ats_matching(parsed_resume_full)
    assert 0.0 <= result.overall_ats_score <= 100.0


def test_strong_resume_beats_empty_resume(parsed_resume_full):
    empty = ParsedResume()
    strong = run_ats_matching(parsed_resume_full)
    weak = run_ats_matching(empty)
    assert strong.overall_ats_score > weak.overall_ats_score


def test_returns_matched_and_missing_skills(parsed_resume_full):
    result = run_ats_matching(parsed_resume_full)
    top = result.top_matches[0]
    assert isinstance(top.matched_skills, list)
    assert isinstance(top.missing_skills, list)
    # Missing skills should not overlap with the candidate's skills.
    resume_skill_set = {s.lower() for s in parsed_resume_full.skills}
    for missing in top.missing_skills:
        assert missing.lower() not in resume_skill_set


def test_empty_jobs_list_returns_zero():
    result = run_ats_matching(ParsedResume(skills=["Python"]), jobs=[])
    assert result.top_matches == []
    assert result.overall_ats_score == 0.0


def test_recommendation_present(parsed_resume_full):
    result = run_ats_matching(parsed_resume_full)
    for match in result.top_matches:
        assert match.recommendation


def test_python_resume_matches_backend_role(parsed_resume_full):
    result = run_ats_matching(parsed_resume_full)
    titles = {m.job_title.lower() for m in result.top_matches}
    assert any("engineer" in t for t in titles)
