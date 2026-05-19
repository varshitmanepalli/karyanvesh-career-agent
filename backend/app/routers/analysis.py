"""Analysis endpoint — returns structured analysis for a session."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status

from ..database import get_collection

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.get("/{session_id}")
async def get_analysis(session_id: str, response: Response):
    resumes = get_collection("resumes")
    resume = await resumes.find_one({"session_id": session_id})
    if not resume:
        raise HTTPException(status_code=404, detail="Session not found.")

    if resume.get("status") != "complete":
        response.status_code = status.HTTP_202_ACCEPTED
        return {"session_id": session_id, "status": resume.get("status", "processing")}

    analyses = get_collection("analyses")
    analysis = await analyses.find_one({"session_id": session_id})
    if not analysis:
        response.status_code = status.HTTP_202_ACCEPTED
        return {"session_id": session_id, "status": "processing"}

    # Strip Mongo's internal _id if present.
    analysis.pop("_id", None)
    # agent_trace and market_insights are stored inline — pass through as-is.
    return analysis
