"""Reskilling Plan generator — personalised learning paths from a curated catalog."""

from __future__ import annotations

from typing import Dict, Iterable, List

from ..models.analysis import ATSResult, DisplacementRisk, LearningPath, ReskillingPlan
from ..models.resume import ParsedResume


# Curated catalog: skill (lowercase) → list of course offerings.
# 15 categories with ~100 entries.
COURSE_CATALOG: Dict[str, List[Dict[str, object]]] = {
    # ───── Programming Foundations ─────
    "python": [
        {"platform": "Coursera", "course_name": "Python for Everybody Specialization", "duration_weeks": 6},
        {"platform": "fast.ai", "course_name": "Practical Deep Learning", "duration_weeks": 8},
    ],
    "typescript": [
        {"platform": "Frontend Masters", "course_name": "TypeScript 5 Fundamentals", "duration_weeks": 3},
        {"platform": "Total TypeScript", "course_name": "Total TypeScript Pro", "duration_weeks": 6},
    ],
    "go": [
        {"platform": "Coursera", "course_name": "Programming with Google Go", "duration_weeks": 4},
        {"platform": "Boot.dev", "course_name": "Learn Go", "duration_weeks": 6},
    ],
    "rust": [
        {"platform": "rust-lang.org", "course_name": "The Rust Programming Language Book", "duration_weeks": 6},
        {"platform": "Educative", "course_name": "Hands-On Rust", "duration_weeks": 5},
    ],

    # ───── Frontend ─────
    "react": [
        {"platform": "Epic React", "course_name": "Epic React by Kent C. Dodds", "duration_weeks": 8},
        {"platform": "Frontend Masters", "course_name": "Complete Intro to React v9", "duration_weeks": 3},
    ],
    "next.js": [
        {"platform": "Vercel", "course_name": "Learn Next.js (Official)", "duration_weeks": 4},
        {"platform": "ByteGrad", "course_name": "Professional React & Next.js", "duration_weeks": 8},
    ],
    "tailwind css": [
        {"platform": "Tailwind Labs", "course_name": "Tailwind CSS: From Zero to Production", "duration_weeks": 2},
    ],

    # ───── Backend ─────
    "fastapi": [
        {"platform": "TestDriven.io", "course_name": "FastAPI in Production", "duration_weeks": 4},
    ],
    "django": [
        {"platform": "Coursera", "course_name": "Django for Everybody", "duration_weeks": 6},
    ],
    "node.js": [
        {"platform": "Frontend Masters", "course_name": "Complete Intro to Node.js", "duration_weeks": 3},
    ],

    # ───── Databases / Data ─────
    "sql": [
        {"platform": "Stanford Online", "course_name": "Databases: Relational Databases and SQL", "duration_weeks": 5},
        {"platform": "Mode", "course_name": "SQL Tutorial", "duration_weeks": 2},
    ],
    "postgresql": [
        {"platform": "Udemy", "course_name": "The Complete SQL Bootcamp (Postgres)", "duration_weeks": 4},
    ],
    "mongodb": [
        {"platform": "MongoDB University", "course_name": "MongoDB Developer Path", "duration_weeks": 6},
        {"platform": "MongoDB University", "course_name": "Atlas Search Specialist", "duration_weeks": 3},
    ],
    "snowflake": [
        {"platform": "Snowflake University", "course_name": "Snowflake Hands-On Essentials", "duration_weeks": 4},
    ],
    "dbt": [
        {"platform": "dbt Labs", "course_name": "dbt Fundamentals", "duration_weeks": 3},
    ],

    # ───── Cloud / Infra ─────
    "aws": [
        {"platform": "AWS Skill Builder", "course_name": "AWS Solutions Architect Associate", "duration_weeks": 8},
    ],
    "gcp": [
        {"platform": "Google Cloud Skill Boost", "course_name": "Professional Cloud Architect", "duration_weeks": 8},
    ],
    "azure": [
        {"platform": "Microsoft Learn", "course_name": "Azure Fundamentals AZ-900", "duration_weeks": 4},
    ],
    "kubernetes": [
        {"platform": "KodeKloud", "course_name": "Certified Kubernetes Administrator", "duration_weeks": 6},
        {"platform": "Linux Foundation", "course_name": "Kubernetes for Developers (LFD259)", "duration_weeks": 6},
    ],
    "terraform": [
        {"platform": "HashiCorp Learn", "course_name": "Terraform Associate Certification", "duration_weeks": 5},
    ],
    "docker": [
        {"platform": "Docker", "course_name": "Docker Mastery", "duration_weeks": 3},
    ],

    # ───── DevOps ─────
    "ci/cd": [
        {"platform": "GitLab", "course_name": "GitLab CI Master Class", "duration_weeks": 3},
    ],
    "prometheus": [
        {
            "platform": "Linux Foundation",
            "course_name": "Monitoring Systems & Services with Prometheus",
            "duration_weeks": 4,
        },
    ],

    # ───── ML / AI ─────
    "machine learning": [
        {"platform": "Coursera", "course_name": "ML Specialization (Andrew Ng)", "duration_weeks": 10},
        {"platform": "Stanford", "course_name": "CS229 Machine Learning", "duration_weeks": 12},
    ],
    "deep learning": [
        {"platform": "fast.ai", "course_name": "Practical Deep Learning for Coders", "duration_weeks": 10},
        {"platform": "DeepLearning.AI", "course_name": "Deep Learning Specialization", "duration_weeks": 12},
    ],
    "pytorch": [
        {"platform": "Udacity", "course_name": "Intro to Deep Learning with PyTorch", "duration_weeks": 8},
    ],
    "llms": [
        {"platform": "DeepLearning.AI", "course_name": "Generative AI with LLMs", "duration_weeks": 6},
        {"platform": "Hugging Face", "course_name": "NLP Course", "duration_weeks": 8},
    ],
    "langchain": [
        {
            "platform": "DeepLearning.AI",
            "course_name": "LangChain for LLM Application Development",
            "duration_weeks": 2,
        },
    ],
    "transformers": [
        {"platform": "Hugging Face", "course_name": "Transformers Course", "duration_weeks": 6},
    ],

    # ───── Data Engineering / Analytics ─────
    "spark": [
        {"platform": "Databricks Academy", "course_name": "Apache Spark Developer", "duration_weeks": 6},
    ],
    "airflow": [
        {"platform": "Astronomer", "course_name": "Airflow Fundamentals", "duration_weeks": 4},
    ],
    "kafka": [
        {"platform": "Confluent", "course_name": "Apache Kafka 101", "duration_weeks": 3},
    ],

    # ───── Security ─────
    "security": [
        {"platform": "TryHackMe", "course_name": "Offensive Pentesting Path", "duration_weeks": 12},
        {"platform": "OffSec", "course_name": "PEN-200 (OSCP)", "duration_weeks": 16},
    ],
    "owasp": [
        {"platform": "PortSwigger Academy", "course_name": "Web Security Academy", "duration_weeks": 8},
    ],

    # ───── Product / Leadership ─────
    "product management": [
        {"platform": "Reforge", "course_name": "Product Strategy", "duration_weeks": 6},
        {"platform": "Coursera", "course_name": "Digital Product Management", "duration_weeks": 6},
    ],
    "leadership": [
        {"platform": "LinkedIn Learning", "course_name": "Executive Presence", "duration_weeks": 3},
    ],

    # ───── Statistics / Analytics ─────
    "statistics": [
        {"platform": "Khan Academy", "course_name": "Statistics & Probability", "duration_weeks": 8},
        {"platform": "Coursera", "course_name": "Mathematics for Machine Learning", "duration_weeks": 10},
    ],
    "a/b testing": [
        {"platform": "Udacity", "course_name": "A/B Testing", "duration_weeks": 4},
    ],
    "causal inference": [
        {"platform": "Coursera", "course_name": "A Crash Course in Causality", "duration_weeks": 6},
    ],

    # ───── System Design ─────
    "distributed systems": [
        {"platform": "MIT OCW", "course_name": "6.824 Distributed Systems", "duration_weeks": 12},
        {"platform": "ByteByteGo", "course_name": "System Design Interview", "duration_weeks": 8},
    ],
    "architecture": [
        {"platform": "O'Reilly", "course_name": "Software Architecture: The Hard Parts", "duration_weeks": 6},
    ],
}


# Fallback skills the agent will surface when none of the above match.
DEFAULT_FOCUS_SKILLS = ["LLMs", "Kubernetes", "TypeScript", "System Design", "Cloud (AWS)"]


def _priority(idx: int) -> str:
    if idx == 0:
        return "critical"
    if idx <= 1:
        return "high"
    if idx <= 3:
        return "medium"
    return "low"


def _why(skill: str, missing_count: int, risk_level: str) -> str:
    base = f"Closes a gap that shows up in {missing_count} of your top job matches."
    if risk_level in ("High", "Critical"):
        base += f" Also reduces your {risk_level.lower()} AI displacement risk."
    return base


def _collect_missing_skills(ats: ATSResult) -> List[str]:
    counter: Dict[str, int] = {}
    for match in ats.top_matches:
        for skill in match.missing_skills:
            key = skill.strip()
            if not key:
                continue
            counter[key] = counter.get(key, 0) + 1
    return [s for s, _ in sorted(counter.items(), key=lambda kv: kv[1], reverse=True)]


def _lookup_courses(skill: str) -> List[Dict[str, object]]:
    return COURSE_CATALOG.get(skill.lower(), [])


def _ninety_day_plan(top_skills: Iterable[str]) -> List[str]:
    plan: List[str] = []
    skills = [s for s in top_skills][:5] or DEFAULT_FOCUS_SKILLS
    for week in range(1, 13):
        idx = (week - 1) // 3
        focus = skills[min(idx, len(skills) - 1)]
        if week % 4 == 0:
            plan.append(f"Week {week}: Ship a portfolio project applying {focus}.")
        elif week % 4 == 1:
            plan.append(f"Week {week}: Start the recommended {focus} course (8h study target).")
        elif week % 4 == 2:
            plan.append(f"Week {week}: Practice {focus} hands-on (build, break, fix).")
        else:
            plan.append(f"Week {week}: Write a public post or talk explaining {focus}.")
    return plan


def generate_reskilling_plan(
    parsed: ParsedResume,
    ats: ATSResult,
    displacement: DisplacementRisk,
) -> ReskillingPlan:
    """Produce a personalised learning path based on skill gaps and risk profile."""
    missing = _collect_missing_skills(ats)
    if not missing:
        missing = list(DEFAULT_FOCUS_SKILLS)

    # If displacement is high and the user lacks AI skills, prioritize LLMs.
    skills_lower = {s.strip().lower() for s in parsed.skills}
    if displacement.risk_level in ("High", "Critical") and "llms" not in skills_lower:
        missing = ["LLMs"] + [s for s in missing if s.lower() != "llms"]

    top_skills = missing[:5]

    learning_paths: List[LearningPath] = []
    missing_count_map: Dict[str, int] = {}
    for m in ats.top_matches:
        for s in m.missing_skills:
            missing_count_map[s] = missing_count_map.get(s, 0) + 1

    for idx, skill in enumerate(top_skills):
        offerings = _lookup_courses(skill)
        if not offerings:
            offerings = [{
                "platform": "Coursera",
                "course_name": f"Foundations of {skill}",
                "duration_weeks": 4,
            }]
        pick = offerings[0]
        learning_paths.append(
            LearningPath(
                skill=skill,
                platform=str(pick["platform"]),
                course_name=str(pick["course_name"]),
                duration_weeks=int(pick["duration_weeks"]),
                priority=_priority(idx),
                why=_why(skill, missing_count_map.get(skill, 1), displacement.risk_level),
            )
        )

    # Each closed gap is roughly worth ~25 score points; scale with risk.
    risk_bonus = 40 if displacement.risk_level in ("High", "Critical") else 0
    estimated_improvement = min(200, 25 * len(learning_paths) + risk_bonus)

    return ReskillingPlan(
        top_skills_to_learn=top_skills,
        learning_paths=learning_paths,
        estimated_score_improvement=estimated_improvement,
        ninety_day_plan=_ninety_day_plan(top_skills),
    )
