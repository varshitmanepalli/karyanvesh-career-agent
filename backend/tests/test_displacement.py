"""AI displacement risk tests."""

from __future__ import annotations

import pytest

from app.models.resume import ParsedResume, WorkExperienceEntry
from app.services.displacement import (
    ROLE_AUTOMATION_TABLE,
    assess_displacement_risk,
)


def test_known_role_uses_lookup_table(parsed_resume_full):
    result = assess_displacement_risk(parsed_resume_full)
    assert 0.0 <= result.score <= 100.0
    assert result.risk_level in {"Low", "Medium", "High", "Critical"}


def test_data_entry_is_high_risk():
    parsed = ParsedResume(
        current_title="Data Entry Specialist",
        skills=["Excel"],
        work_experience=[],
    )
    result = assess_displacement_risk(parsed)
    assert result.risk_level in {"High", "Critical"}


def test_principal_engineer_is_low_risk():
    parsed = ParsedResume(
        current_title="Principal Software Engineer",
        skills=["Python", "Architecture", "Leadership", "Distributed Systems"],
    )
    result = assess_displacement_risk(parsed)
    assert result.risk_level in {"Low", "Medium"}


def test_ai_skills_reduce_risk():
    base = ParsedResume(
        current_title="Junior Software Engineer",
        skills=["Python"],
    )
    base_result = assess_displacement_risk(base)

    augmented = ParsedResume(
        current_title="Junior Software Engineer",
        skills=["Python", "Machine Learning", "PyTorch", "LLMs", "Transformers"],
    )
    aug_result = assess_displacement_risk(augmented)

    assert aug_result.score < base_result.score


def test_timeline_within_bounds(parsed_resume_full):
    result = assess_displacement_risk(parsed_resume_full)
    assert 1 <= result.timeline_years <= 10


def test_protective_skills_listed(parsed_resume_full):
    result = assess_displacement_risk(parsed_resume_full)
    assert len(result.protective_skills) >= 1


def test_automation_threats_listed(parsed_resume_full):
    result = assess_displacement_risk(parsed_resume_full)
    assert len(result.top_automation_threats) >= 1


def test_repetitive_work_increases_risk():
    repetitive = ParsedResume(
        current_title="Software Engineer",
        skills=["Python"],
        work_experience=[
            WorkExperienceEntry(
                title="Engineer",
                company="Co",
                duration="3yr",
                responsibilities=["Manual data entry", "Spreadsheet formatting", "Weekly report"],
            )
        ],
    )
    other = ParsedResume(
        current_title="Software Engineer",
        skills=["Python"],
        work_experience=[
            WorkExperienceEntry(
                title="Engineer",
                company="Co",
                duration="3yr",
                responsibilities=["Designed distributed system", "Reviewed RFCs"],
            )
        ],
    )
    rep = assess_displacement_risk(repetitive)
    other_r = assess_displacement_risk(other)
    assert rep.score > other_r.score


def test_unknown_role_uses_default():
    parsed = ParsedResume(current_title="Mystery Wizard")
    result = assess_displacement_risk(parsed)
    assert 0.0 <= result.score <= 100.0


def test_role_table_keys_are_lowercase():
    for k in ROLE_AUTOMATION_TABLE:
        assert k == k.lower()
