"""AI Displacement Risk Index — estimates automation exposure over 3-5 years.

Combines a hardcoded role automation table, a repetitive-task ratio derived from
work-experience keywords, and a penalty for missing AI/ML skills.
"""

from __future__ import annotations

from typing import Dict, List

from ..models.analysis import DisplacementRisk
from ..models.resume import ParsedResume


# 0-100 baseline automation risk by role family.
ROLE_AUTOMATION_TABLE: Dict[str, int] = {
    # High automation risk: highly repetitive or rule-based work.
    "data entry": 92,
    "telemarketer": 90,
    "bookkeeper": 84,
    "customer service representative": 80,
    "qa tester": 70,
    "translator": 70,
    "paralegal": 68,
    "technical writer": 65,
    "junior analyst": 62,
    "support engineer": 58,

    # Software-engineering ladder.
    "junior software engineer": 55,
    "software engineer i": 52,
    "software engineer ii": 42,
    "software engineer": 38,
    "backend engineer": 36,
    "frontend engineer": 38,
    "full stack engineer": 36,
    "senior software engineer": 28,
    "staff software engineer": 18,
    "principal software engineer": 14,

    # Data + ML — generally protected, but juniors more exposed.
    "data analyst": 58,
    "junior data scientist": 50,
    "data scientist": 30,
    "data engineer": 28,
    "ml engineer": 20,
    "machine learning engineer": 20,
    "llm engineer": 12,
    "applied ml engineer": 18,

    # Infra and security — low risk.
    "devops engineer": 25,
    "sre": 22,
    "site reliability engineer": 22,
    "platform engineer": 20,
    "cloud architect": 18,
    "security engineer": 18,
    "application security engineer": 18,

    # Product + leadership.
    "associate product manager": 45,
    "product manager": 30,
    "senior product manager": 22,
    "group product manager": 18,
}


AI_SKILL_MARKERS = {
    "machine learning", "deep learning", "pytorch", "tensorflow", "scikit-learn",
    "llms", "transformers", "hugging face", "langchain", "rag", "vector databases",
    "ai/ml", "nlp", "computer vision", "mlflow", "vllm",
}


REPETITIVE_KEYWORDS = {
    "data entry", "manual", "spreadsheet", "ticket", "support",
    "documentation", "qa", "testing", "report generation", "reconciliation",
    "weekly report", "copy-paste", "formatting", "transcription",
}


INDUSTRY_DISRUPTION: Dict[str, int] = {
    "tech": 65,
    "finance": 55,
    "media": 60,
    "retail": 50,
    "healthcare": 35,
    "education": 40,
    "government": 25,
    "manufacturing": 45,
}


def _baseline_role_risk(title: str) -> int:
    if not title:
        return 45
    lower = title.lower()
    # Prefer the longest matching key.
    best_match = ""
    for key in ROLE_AUTOMATION_TABLE:
        if key in lower and len(key) > len(best_match):
            best_match = key
    if best_match:
        return ROLE_AUTOMATION_TABLE[best_match]
    return 45  # default mid risk for unknown roles


def _repetitive_task_ratio(parsed: ParsedResume) -> float:
    """0-1: fraction of responsibilities that look automation-friendly."""
    responsibilities: List[str] = []
    for w in parsed.work_experience:
        responsibilities.extend(w.responsibilities)
    if not responsibilities:
        return 0.3  # neutral default
    hits = 0
    for r in responsibilities:
        lower = r.lower()
        if any(kw in lower for kw in REPETITIVE_KEYWORDS):
            hits += 1
    return min(1.0, hits / max(1, len(responsibilities)))


def _ai_skill_coverage(parsed: ParsedResume) -> float:
    """0-1 fraction of AI/ML markers present in the resume's skills."""
    skills_lower = {s.strip().lower() for s in parsed.skills}
    overlap = len(skills_lower & AI_SKILL_MARKERS)
    return min(1.0, overlap / 4.0)


def _risk_level(score: float) -> str:
    if score >= 75:
        return "Critical"
    if score >= 55:
        return "High"
    if score >= 35:
        return "Medium"
    return "Low"


def _timeline_years(score: float) -> int:
    if score >= 75:
        return 2
    if score >= 55:
        return 3
    if score >= 35:
        return 5
    return 7


def _automation_threats(parsed: ParsedResume) -> List[str]:
    threats: List[str] = []
    title = (parsed.current_title or "").lower()
    if any(t in title for t in ("junior", "associate", "i", "ii")):
        threats.append("Entry-level tasks increasingly handled by AI copilots")
    if any(("test" in r.lower() or "qa" in r.lower()) for w in parsed.work_experience for r in w.responsibilities):
        threats.append("Automated test generation and triage")
    if any(("documentation" in r.lower() or "report" in r.lower())
           for w in parsed.work_experience for r in w.responsibilities):
        threats.append("LLM-generated documentation and reporting")
    skills_lower = {s.strip().lower() for s in parsed.skills}
    if not (skills_lower & AI_SKILL_MARKERS):
        threats.append("Lack of AI/ML literacy limits adaptation options")
    if not threats:
        threats.append("General-purpose coding agents accelerating routine work")
    return threats[:4]


def _protective_skills(parsed: ParsedResume) -> List[str]:
    skills_lower = {s.strip().lower() for s in parsed.skills}
    protective = []
    if "leadership" in skills_lower or "stakeholder management" in skills_lower:
        protective.append("People leadership")
    if skills_lower & AI_SKILL_MARKERS:
        protective.append("AI/ML technical depth")
    if "architecture" in skills_lower or "distributed systems" in skills_lower:
        protective.append("Systems architecture")
    if "security" in skills_lower or "cryptography" in skills_lower:
        protective.append("Security expertise")
    if "product management" in skills_lower:
        protective.append("Product judgement")
    if not protective:
        protective.append("Cross-functional collaboration")
    return protective[:5]


def assess_displacement_risk(parsed: ParsedResume) -> DisplacementRisk:
    """Compute a 0-100 displacement risk score with supporting context."""
    base = _baseline_role_risk(parsed.current_title)
    repetitive = _repetitive_task_ratio(parsed)
    ai_coverage = _ai_skill_coverage(parsed)

    # Weighted combination, then dampen by AI skill coverage.
    raw = base * 0.6 + repetitive * 100 * 0.2 + INDUSTRY_DISRUPTION["tech"] * 0.2
    adjusted = raw * (1.0 - 0.35 * ai_coverage)
    adjusted = max(0.0, min(100.0, adjusted))

    return DisplacementRisk(
        score=round(adjusted, 2),
        risk_level=_risk_level(adjusted),
        top_automation_threats=_automation_threats(parsed),
        protective_skills=_protective_skills(parsed),
        timeline_years=_timeline_years(adjusted),
    )
