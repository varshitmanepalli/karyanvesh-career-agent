"""Interview router — create session, fetch session, Vapi webhook, complete."""

from __future__ import annotations

import logging
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request

from ..config import settings
from ..database import (
    ANALYSES_COLLECTION,
    INTERVIEWS_COLLECTION,
    JOBS_COLLECTION,
    RESUMES_COLLECTION,
    get_collection,
)
from ..models.interview import (
    CreateInterviewRequest,
    InterviewQuestion,
    InterviewSession,
)
from ..services.interview_service import interview_service

router = APIRouter(prefix="/api/interview", tags=["interview"])
logger = logging.getLogger(__name__)


def _serialise(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _serialise(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_serialise(v) for v in value]
    return value


@router.post("/create")
async def create_interview_session(request: CreateInterviewRequest):
    """Create a mock interview session for one of the user's top ATS matches."""
    analyses = get_collection(ANALYSES_COLLECTION)
    analysis = await analyses.find_one({"session_id": request.analysis_session_id})
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis session not found")

    ats = analysis.get("ats_result", {}) or {}
    top_matches = ats.get("top_matches", []) or []
    if not top_matches:
        raise HTTPException(
            status_code=400, detail="No ATS matches found for this session"
        )

    job_index = max(0, min(request.job_index, len(top_matches) - 1))
    job = top_matches[job_index]

    jobs = get_collection(JOBS_COLLECTION)
    job_doc = await jobs.find_one({"title": job.get("job_title", "")})
    job_description = (
        job_doc.get("description", "")
        if job_doc
        else f"Senior role in {job.get('job_title', 'technology')}"
    )
    required_skills = (
        job_doc.get("required_skills", [])
        if job_doc
        else job.get("matched_skills", [])
    )
    missing_skills = job.get("missing_skills", []) or []

    resumes = get_collection(RESUMES_COLLECTION)
    resume = await resumes.find_one({"session_id": request.analysis_session_id})
    parsed = (resume or {}).get("parsed", {}) if resume else {}
    years_exp = parsed.get("years_of_experience", 3) if parsed else 3
    current_title = parsed.get("current_title", "Software Engineer") if parsed else "Software Engineer"

    questions = await interview_service.generate_questions(
        job_title=job.get("job_title", "Software Engineer"),
        job_description=job_description,
        required_skills=required_skills,
        missing_skills=missing_skills,
        years_experience=years_exp,
        current_title=current_title,
    )

    session = InterviewSession(
        analysis_session_id=request.analysis_session_id,
        job_title=job.get("job_title", "Software Engineer"),
        company=job.get("company", "Tech Company"),
        questions=questions,
        status="created",
    )

    interviews = get_collection(INTERVIEWS_COLLECTION)
    await interviews.insert_one(_serialise(session.model_dump()))

    webhook_url = f"{settings.backend_url.rstrip('/')}/api/interview/webhook"
    vapi_config = interview_service.build_vapi_assistant_config(
        interview_session_id=session.session_id,
        job_title=session.job_title,
        company=session.company,
        questions=questions,
        webhook_url=webhook_url,
    )

    return {
        "session_id": session.session_id,
        "job_title": session.job_title,
        "company": session.company,
        "questions_count": len(questions),
        "questions": [q.model_dump() for q in questions],
        "vapi_config": vapi_config,
        "vapi_api_key": settings.vapi_api_key,
        "fallback_mode": not bool(settings.vapi_api_key),
    }


@router.get("/{session_id}")
async def get_interview_session(session_id: str):
    """Fetch a stored interview session by id."""
    interviews = get_collection(INTERVIEWS_COLLECTION)
    session = await interviews.find_one({"session_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")
    session.pop("_id", None)
    return session


@router.post("/webhook")
async def vapi_webhook(request: Request, background_tasks: BackgroundTasks):
    """Receive Vapi call lifecycle and transcript events."""
    try:
        payload = await request.json()
    except Exception as exc:
        logger.error("Webhook JSON parse error: %s", exc)
        return {"status": "error", "detail": "invalid json"}

    message = payload.get("message", {}) if isinstance(payload, dict) else {}
    msg_type = message.get("type", "")
    call = message.get("call", {}) or {}
    interview_session_id = (
        (call.get("metadata") or {}).get("interview_session_id")
        or request.headers.get("x-vapi-secret", "")
    )

    if not interview_session_id:
        return {"status": "ignored"}

    interviews = get_collection(INTERVIEWS_COLLECTION)

    if msg_type == "call-started":
        await interviews.update_one(
            {"session_id": interview_session_id},
            {
                "$set": {
                    "status": "in_progress",
                    "vapi_call_id": call.get("id", ""),
                }
            },
        )
    elif msg_type == "transcript":
        transcript_entry = {
            "role": message.get("role", "unknown"),
            "content": message.get("transcript", ""),
            "timestamp": datetime.utcnow().isoformat(),
        }
        existing = await interviews.find_one({"session_id": interview_session_id})
        messages = list((existing or {}).get("messages", []))
        messages.append(transcript_entry)
        await interviews.update_one(
            {"session_id": interview_session_id},
            {"$set": {"messages": messages}},
        )
    elif msg_type == "call-ended":
        background_tasks.add_task(_finalize_interview, interview_session_id)

    return {"status": "ok"}


@router.post("/{session_id}/complete")
async def complete_interview_manually(session_id: str, body: dict):
    """Finalise a text-fallback interview submitted by the frontend."""
    interviews = get_collection(INTERVIEWS_COLLECTION)
    session = await interviews.find_one({"session_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")

    messages = body.get("messages", []) or []
    question_objs = [
        InterviewQuestion(**q) for q in session.get("questions", [])
    ]

    evaluations = await interview_service.evaluate_answers(question_objs, messages)
    overall_score, overall_feedback = interview_service.compute_overall_score(
        evaluations
    )

    await interviews.update_one(
        {"session_id": session_id},
        {
            "$set": {
                "messages": messages,
                "evaluations": [e.model_dump() for e in evaluations],
                "overall_score": overall_score,
                "overall_feedback": overall_feedback,
                "status": "completed",
                "completed_at": datetime.utcnow().isoformat(),
            }
        },
    )

    return {
        "session_id": session_id,
        "overall_score": overall_score,
        "overall_feedback": overall_feedback,
        "evaluations": [e.model_dump() for e in evaluations],
    }


async def _finalize_interview(interview_session_id: str):
    """Background task — evaluate transcript and persist final score."""
    interviews = get_collection(INTERVIEWS_COLLECTION)
    try:
        session_doc = await interviews.find_one({"session_id": interview_session_id})
        if not session_doc:
            return

        question_objs = [
            InterviewQuestion(**q) for q in session_doc.get("questions", [])
        ]
        messages = session_doc.get("messages", []) or []

        evaluations = await interview_service.evaluate_answers(
            question_objs, messages
        )
        overall_score, overall_feedback = interview_service.compute_overall_score(
            evaluations
        )

        await interviews.update_one(
            {"session_id": interview_session_id},
            {
                "$set": {
                    "evaluations": [e.model_dump() for e in evaluations],
                    "overall_score": overall_score,
                    "overall_feedback": overall_feedback,
                    "status": "completed",
                    "completed_at": datetime.utcnow().isoformat(),
                }
            },
        )
    except Exception as exc:
        logger.error(
            "Interview finalization failed for %s: %s", interview_session_id, exc
        )
        await interviews.update_one(
            {"session_id": interview_session_id},
            {"$set": {"status": "error"}},
        )
