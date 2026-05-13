"""Analysis result models."""

from __future__ import annotations

from typing import Dict, List

from pydantic import BaseModel, Field


class JobMatch(BaseModel):
    job_title: str
    company: str
    match_score: float
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    recommendation: str = ""


class ATSResult(BaseModel):
    session_id: str
    top_matches: List[JobMatch] = Field(default_factory=list)
    overall_ats_score: float = 0.0


class CareerScore(BaseModel):
    total: int = 0
    breakdown: Dict[str, float] = Field(default_factory=dict)
    percentile: float = 0.0
    grade: str = "C"
    label: str = "Developing"


class DisplacementRisk(BaseModel):
    score: float = 0.0
    risk_level: str = "Low"
    top_automation_threats: List[str] = Field(default_factory=list)
    protective_skills: List[str] = Field(default_factory=list)
    timeline_years: int = 5


class LearningPath(BaseModel):
    skill: str
    platform: str
    course_name: str
    duration_weeks: int
    priority: str = "medium"
    why: str = ""


class ReskillingPlan(BaseModel):
    top_skills_to_learn: List[str] = Field(default_factory=list)
    learning_paths: List[LearningPath] = Field(default_factory=list)
    estimated_score_improvement: int = 0
    ninety_day_plan: List[str] = Field(default_factory=list)


class CareerAnalysis(BaseModel):
    """Composite of every analysis stage for a session."""

    session_id: str
    ats_result: ATSResult
    career_score: CareerScore
    displacement_risk: DisplacementRisk
    reskilling_plan: ReskillingPlan
