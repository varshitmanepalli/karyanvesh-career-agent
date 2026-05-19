"""Resume upload endpoint — kicks off the full agent pipeline."""

from __future__ import annotations

import logging
import uuid

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile, status

from ..database import get_collection
from ..services.gemini_agent import run_pipeline
from ..services.resume_parser import extract_text_from_pdf, fallback_parse, parse_resume

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/resume", tags=["resume"])

MAX_BYTES = 5 * 1024 * 1024  # 5MB


@router.post("/upload", status_code=status.HTTP_202_ACCEPTED)
async def upload_resume(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    career_goal: str = "",
) -> dict:
    if file.content_type not in ("application/pdf", "application/x-pdf"):
        # Allow common variant where content_type isn't set
        if file.filename and not file.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF uploads are supported.")

    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(pdf_bytes) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="PDF exceeds 5MB limit.")

    session_id = str(uuid.uuid4())

    # Up-front lightweight parse so the response carries something useful.
    try:
        text = extract_text_from_pdf(pdf_bytes)
        preview = fallback_parse(text)
    except Exception as exc:
        logger.exception("Could not preview-parse uploaded resume: %s", exc)
        raise HTTPException(status_code=400, detail="Could not read PDF.") from exc

    resumes = get_collection("resumes")
    await resumes.update_one(
        {"session_id": session_id},
        {
            "$set": {
                "session_id": session_id,
                "filename": file.filename or "resume.pdf",
                "parsed": preview.model_dump(),
                "status": "processing",
            }
        },
        upsert=True,
    )

    background_tasks.add_task(
        _run_and_log, pdf_bytes, session_id,
        file.filename or "resume.pdf", career_goal,
    )

    return {
        "session_id": session_id,
        "status": "processing",
        "parsed_resume": preview.model_dump(),
    }


async def _run_and_log(
    pdf_bytes: bytes, session_id: str, filename: str, career_goal: str = ""
) -> None:
    try:
        await run_pipeline(
            pdf_bytes, session_id=session_id,
            filename=filename, career_goal=career_goal,
        )
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Pipeline failed for session %s: %s", session_id, exc)
        resumes = get_collection("resumes")
        await resumes.update_one(
            {"session_id": session_id},
            {"$set": {"status": "failed", "error": str(exc)}},
            upsert=True,
        )


__all__ = ["router", "parse_resume"]
