"""Career Score Engine — 0-1000 composite score across 5 dimensions."""

from __future__ import annotations

from typing import Dict

from ..models.analysis import ATSResult, CareerScore
from ..models.resume import ParsedResume


WEIGHTS: Dict[str, float] = {
    "ats_alignment": 0.25,
    "experience_depth": 0.20,
    "skills_breadth": 0.20,
    "education_premium": 0.15,
    "market_readiness": 0.20,
}


SENIORITY_HINTS: Dict[str, float] = {
    "principal": 1.0,
    "staff": 0.95,
    "senior": 0.85,
    "lead": 0.8,
    "manager": 0.75,
    "engineer ii": 0.6,
    "engineer i": 0.45,
    "junior": 0.4,
    "associate": 0.4,
    "intern": 0.25,
}


TIER_ONE_INSTITUTIONS = {
    "mit", "stanford", "harvard", "berkeley", "cmu", "caltech",
    "oxford", "cambridge", "eth zurich", "princeton", "yale",
    "iit", "iisc", "iim",
}

RECENT_SKILLS = {
    "rust", "next.js", "typescript", "kubernetes", "terraform",
    "langchain", "llms", "transformers", "pytorch", "hugging face",
    "vllm", "vector databases", "ray", "dbt", "snowflake", "fastapi",
}


def _seniority_multiplier(title: str) -> float:
    if not title:
        return 0.55
    lower = title.lower()
    for hint, mult in SENIORITY_HINTS.items():
        if hint in lower:
            return mult
    return 0.55


def score_experience_depth(parsed: ParsedResume) -> float:
    """Return 0-1 score weighting years of experience by role seniority."""
    years = max(0, min(parsed.years_of_experience, 20))
    base = years / 20.0  # cap at 20 years
    multiplier = _seniority_multiplier(parsed.current_title)
    return round(min(1.0, base * 0.6 + multiplier * 0.4), 4)


def score_skills_breadth(parsed: ParsedResume) -> float:
    """0-1 based on unique skills count, capped at 30."""
    unique = len({s.strip().lower() for s in parsed.skills if s and s.strip()})
    return round(min(1.0, unique / 30.0), 4)


def score_ats_alignment(ats: ATSResult) -> float:
    """0-1 from the ATS overall score (0-100)."""
    return round(min(1.0, max(0.0, (ats.overall_ats_score or 0.0) / 100.0)), 4)


def _degree_weight(degree: str) -> float:
    lower = (degree or "").lower()
    if any(token in lower for token in ("phd", "doctor", "d.phil")):
        return 1.0
    if any(token in lower for token in ("master", "msc", "m.tech", "mba", "m.s.")):
        return 0.85
    if any(token in lower for token in ("bachelor", "bsc", "btech", "b.s.", "b.e.")):
        return 0.7
    if any(token in lower for token in ("associate", "diploma")):
        return 0.5
    if not lower.strip():
        return 0.0
    return 0.55


def _institution_weight(institution: str) -> float:
    lower = (institution or "").lower()
    if not lower:
        return 0.5
    for tier_one in TIER_ONE_INSTITUTIONS:
        if tier_one in lower:
            return 1.0
    return 0.6


def score_education_premium(parsed: ParsedResume) -> float:
    if not parsed.education:
        return 0.4
    best = 0.0
    for entry in parsed.education:
        score = 0.6 * _degree_weight(entry.degree) + 0.4 * _institution_weight(entry.institution)
        best = max(best, score)
    return round(min(1.0, best), 4)


def score_market_readiness(parsed: ParsedResume) -> float:
    cert_score = min(1.0, len(parsed.certifications) / 3.0)
    skills_lower = {s.strip().lower() for s in parsed.skills}
    recency_overlap = len(skills_lower & RECENT_SKILLS)
    recency_score = min(1.0, recency_overlap / 6.0)
    return round(0.4 * cert_score + 0.6 * recency_score, 4)


def _grade_for(total: int) -> tuple[str, str]:
    if total >= 900:
        return "S", "Elite — top 1%"
    if total >= 800:
        return "A", "Senior Ready"
    if total >= 650:
        return "B", "Mid-Senior"
    if total >= 500:
        return "C", "Developing"
    if total >= 350:
        return "D", "Early Career"
    return "D", "Foundational"


def _percentile_for(total: int) -> float:
    """Map a 0-1000 score to an approximate percentile against a synthetic distribution."""
    # Squash via a piecewise-linear curve calibrated to feel honest.
    if total <= 100:
        return round(total * 0.05, 1)
    if total <= 400:
        return round(5 + (total - 100) * 0.10, 1)
    if total <= 700:
        return round(35 + (total - 400) * 0.13, 1)
    if total <= 900:
        return round(74 + (total - 700) * 0.10, 1)
    return round(min(99.5, 94 + (total - 900) * 0.05), 1)


def compute_career_score(parsed: ParsedResume, ats: ATSResult) -> CareerScore:
    """Aggregate the five dimensions into a 0-1000 composite Career Score."""
    breakdown_raw: Dict[str, float] = {
        "ats_alignment": score_ats_alignment(ats),
        "experience_depth": score_experience_depth(parsed),
        "skills_breadth": score_skills_breadth(parsed),
        "education_premium": score_education_premium(parsed),
        "market_readiness": score_market_readiness(parsed),
    }

    weighted_total = sum(breakdown_raw[k] * WEIGHTS[k] for k in WEIGHTS)
    total = int(round(weighted_total * 1000))
    total = max(0, min(1000, total))

    grade, label = _grade_for(total)
    percentile = _percentile_for(total)

    # Surface breakdown as 0-200 values (each dimension's contribution out of 1000).
    breakdown_display = {
        k: round(breakdown_raw[k] * WEIGHTS[k] * 1000, 2) for k in WEIGHTS
    }

    return CareerScore(
        total=total,
        breakdown=breakdown_display,
        percentile=percentile,
        grade=grade,
        label=label,
    )
