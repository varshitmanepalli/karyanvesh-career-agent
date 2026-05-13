"""Reskilling plan tests."""

from __future__ import annotations

import pytest

from app.models.analysis import ATSResult, DisplacementRisk, JobMatch
from app.models.resume import ParsedResume
from app.services.reskilling import COURSE_CATALOG, generate_reskilling_plan


def _ats_with_missing(missing: list[str]) -> ATSResult:
    return ATSResult(
        session_id="s",
        top_matches=[
            JobMatch(
                job_title="Senior Backend Engineer",
                company="Stripe",
                match_score=70.0,
                matched_skills=["Python"],
                missing_skills=missing,
                recommendation="x",
            )
        ],
        overall_ats_score=70.0,
    )


def _risk(level: str = "Medium") -> DisplacementRisk:
    return DisplacementRisk(score=50.0, risk_level=level, timeline_years=4)


def test_plan_generates_top_skills(parsed_resume_full):
    ats = _ats_with_missing(["Kubernetes", "Terraform", "GraphQL"])
    plan = generate_reskilling_plan(parsed_resume_full, ats, _risk())
    assert plan.top_skills_to_learn
    assert "Kubernetes" in plan.top_skills_to_learn


def test_plan_has_learning_paths(parsed_resume_full):
    ats = _ats_with_missing(["Kubernetes", "Terraform"])
    plan = generate_reskilling_plan(parsed_resume_full, ats, _risk())
    assert len(plan.learning_paths) >= 1
    assert all(lp.duration_weeks > 0 for lp in plan.learning_paths)
    assert all(lp.platform for lp in plan.learning_paths)


def test_ninety_day_plan_is_twelve_weeks(parsed_resume_full):
    ats = _ats_with_missing(["Python"])
    plan = generate_reskilling_plan(parsed_resume_full, ats, _risk())
    assert len(plan.ninety_day_plan) == 12


def test_high_risk_prioritises_llms(parsed_resume_junior):
    # Junior with no LLM skills + high risk → LLMs should be top priority.
    ats = _ats_with_missing(["Kubernetes"])
    plan = generate_reskilling_plan(parsed_resume_junior, ats, _risk("Critical"))
    assert plan.top_skills_to_learn[0] == "LLMs"


def test_estimated_improvement_in_range(parsed_resume_full):
    ats = _ats_with_missing(["Kubernetes", "Terraform", "GraphQL"])
    plan = generate_reskilling_plan(parsed_resume_full, ats, _risk())
    assert 0 <= plan.estimated_score_improvement <= 200


def test_course_catalog_lookup_for_kubernetes(parsed_resume_full):
    ats = _ats_with_missing(["Kubernetes"])
    plan = generate_reskilling_plan(parsed_resume_full, ats, _risk())
    paths = [lp for lp in plan.learning_paths if lp.skill == "Kubernetes"]
    assert paths
    assert "kubernetes" in paths[0].course_name.lower() or "Kubernetes" in paths[0].course_name


def test_no_missing_skills_uses_default(parsed_resume_full):
    ats = ATSResult(session_id="s", top_matches=[], overall_ats_score=0.0)
    plan = generate_reskilling_plan(parsed_resume_full, ats, _risk("Low"))
    assert plan.top_skills_to_learn  # falls back to defaults


def test_course_catalog_has_many_entries():
    assert len(COURSE_CATALOG) >= 30
