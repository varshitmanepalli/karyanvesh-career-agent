"""Career score engine tests."""

from __future__ import annotations

import pytest

from app.models.analysis import ATSResult
from app.models.resume import ParsedResume
from app.services.career_score import (
    compute_career_score,
    score_ats_alignment,
    score_education_premium,
    score_experience_depth,
    score_market_readiness,
    score_skills_breadth,
)


def _ats(score: float) -> ATSResult:
    return ATSResult(session_id="s", top_matches=[], overall_ats_score=score)


def test_total_score_in_range(parsed_resume_full):
    result = compute_career_score(parsed_resume_full, _ats(70.0))
    assert 0 <= result.total <= 1000


def test_grade_assignment_for_high_score(parsed_resume_full):
    result = compute_career_score(parsed_resume_full, _ats(85.0))
    # Senior engineer with strong ATS alignment should reach at least mid-tier.
    assert result.grade in {"S", "A", "B", "C"}
    assert result.total >= 500
    assert result.label  # non-empty


def test_grade_assignment_for_junior(parsed_resume_junior):
    result = compute_career_score(parsed_resume_junior, _ats(10.0))
    assert result.grade in {"C", "D"}


def test_breakdown_has_five_dimensions(parsed_resume_full):
    result = compute_career_score(parsed_resume_full, _ats(50.0))
    assert set(result.breakdown.keys()) == {
        "ats_alignment", "experience_depth", "skills_breadth",
        "education_premium", "market_readiness",
    }


def test_higher_ats_increases_score(parsed_resume_full):
    low = compute_career_score(parsed_resume_full, _ats(20.0))
    high = compute_career_score(parsed_resume_full, _ats(90.0))
    assert high.total > low.total


def test_score_experience_depth_bounds(parsed_resume_junior, parsed_resume_full):
    junior = score_experience_depth(parsed_resume_junior)
    senior = score_experience_depth(parsed_resume_full)
    assert 0.0 <= junior <= 1.0
    assert 0.0 <= senior <= 1.0
    assert senior > junior


def test_score_skills_breadth_capped():
    many_skills = ParsedResume(skills=[f"skill{i}" for i in range(50)])
    assert score_skills_breadth(many_skills) == 1.0


def test_score_ats_alignment_clamps():
    assert score_ats_alignment(_ats(150.0)) == 1.0
    assert score_ats_alignment(_ats(-10.0)) == 0.0


def test_education_premium_for_top_tier(parsed_resume_full):
    score = score_education_premium(parsed_resume_full)
    assert score > 0.7  # Stanford + Bachelor's


def test_education_premium_no_education():
    no_edu = ParsedResume()
    score = score_education_premium(no_edu)
    assert 0 <= score <= 1.0


def test_market_readiness_includes_certs(parsed_resume_full):
    score = score_market_readiness(parsed_resume_full)
    assert score > 0


def test_percentile_in_range(parsed_resume_full):
    result = compute_career_score(parsed_resume_full, _ats(60.0))
    assert 0.0 <= result.percentile <= 100.0
