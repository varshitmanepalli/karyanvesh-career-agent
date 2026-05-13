"""ATS matching engine — TF-IDF cosine similarity between a resume and 50 JDs."""

from __future__ import annotations

import logging
from typing import Iterable, List, Sequence

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ..data.jobs_seed import JOBS_SEED
from ..models.analysis import ATSResult, JobMatch
from ..models.resume import ParsedResume

logger = logging.getLogger(__name__)


def _job_text(job: dict) -> str:
    return " ".join(
        [
            job.get("title", ""),
            job.get("description", ""),
            " ".join(job.get("required_skills", [])),
            " ".join(job.get("preferred_skills", [])),
        ]
    )


def _resume_text(parsed: ParsedResume) -> str:
    parts: List[str] = [
        parsed.current_title or "",
        " ".join(parsed.skills),
        parsed.raw_text or "",
    ]
    for w in parsed.work_experience:
        parts.append(w.title)
        parts.append(w.company)
        parts.extend(w.responsibilities)
    return " ".join(p for p in parts if p).strip()


def _skill_set(skills: Iterable[str]) -> set:
    return {s.strip().lower() for s in skills if s and s.strip()}


def _recommendation(score: float, missing: Sequence[str]) -> str:
    if score >= 75:
        return "Strong match — apply with a tailored cover letter."
    if score >= 55:
        return f"Decent fit. Close gaps in: {', '.join(missing[:3]) or 'core stack'}."
    if score >= 35:
        return f"Stretch role. Prioritise learning: {', '.join(missing[:3]) or 'core stack'}."
    return "Significant gap — focus on adjacent roles first."


def run_ats_matching(
    parsed: ParsedResume,
    jobs: Sequence[dict] | None = None,
    top_k: int = 5,
) -> ATSResult:
    """Score the resume against every JD and return the top K matches."""
    jobs = list(jobs if jobs is not None else JOBS_SEED)
    if not jobs:
        return ATSResult(session_id="", top_matches=[], overall_ats_score=0.0)

    resume_text = _resume_text(parsed) or "empty resume"
    corpus = [resume_text] + [_job_text(j) for j in jobs]

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        min_df=1,
        lowercase=True,
    )
    try:
        matrix = vectorizer.fit_transform(corpus)
    except ValueError:
        return ATSResult(session_id="", top_matches=[], overall_ats_score=0.0)

    sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
    # Convert 0-1 similarities into 0-100 scores
    scores = [round(float(s) * 100.0, 2) for s in sims]

    resume_skill_set = _skill_set(parsed.skills)
    matches: List[JobMatch] = []
    for job, score in zip(jobs, scores):
        required = _skill_set(job.get("required_skills", []))
        preferred = _skill_set(job.get("preferred_skills", []))
        all_required = required | preferred
        matched = sorted({s for s in parsed.skills if s.strip().lower() in all_required})
        missing = sorted(
            {s for s in job.get("required_skills", []) if s.strip().lower() not in resume_skill_set}
        )
        matches.append(
            JobMatch(
                job_title=job.get("title", ""),
                company=job.get("company", ""),
                match_score=score,
                matched_skills=matched,
                missing_skills=missing,
                recommendation=_recommendation(score, missing),
            )
        )

    matches.sort(key=lambda m: m.match_score, reverse=True)
    top = matches[:top_k]
    overall = round(sum(m.match_score for m in top) / len(top), 2) if top else 0.0

    return ATSResult(session_id="", top_matches=top, overall_ats_score=overall)
