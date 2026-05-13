"""Report endpoint — returns the full Career Intelligence Report."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status

from ..database import get_collection

router = APIRouter(prefix="/api/report", tags=["report"])


@router.get("/{session_id}")
async def get_report(session_id: str, response: Response):
    resumes = get_collection("resumes")
    resume = await resumes.find_one({"session_id": session_id})
    if not resume:
        raise HTTPException(status_code=404, detail="Session not found.")

    if resume.get("status") != "complete":
        response.status_code = status.HTTP_202_ACCEPTED
        return {"session_id": session_id, "status": resume.get("status", "processing")}

    reports = get_collection("reports")
    report = await reports.find_one({"session_id": session_id})
    if not report:
        response.status_code = status.HTTP_202_ACCEPTED
        return {"session_id": session_id, "status": "processing"}

    report.pop("_id", None)
    return report
