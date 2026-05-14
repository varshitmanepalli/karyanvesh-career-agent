"""Pydantic models for mock interview sessions and transcripts."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class InterviewQuestion(BaseModel):
    question_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    question: str
    category: str  # "behavioral" | "technical" | "situational" | "gap-based"
    expected_keywords: List[str] = Field(default_factory=list)


class InterviewMessage(BaseModel):
    role: str  # "assistant" | "user"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class InterviewEvaluation(BaseModel):
    question_id: str
    question: str
    user_answer: str
    score: int  # 0-10
    feedback: str
    missed_keywords: List[str] = Field(default_factory=list)


class InterviewSession(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    analysis_session_id: str
    job_title: str
    company: str
    questions: List[InterviewQuestion] = Field(default_factory=list)
    messages: List[InterviewMessage] = Field(default_factory=list)
    evaluations: List[InterviewEvaluation] = Field(default_factory=list)
    overall_score: Optional[int] = None  # 0-100
    overall_feedback: Optional[str] = None
    vapi_call_id: Optional[str] = None
    status: str = "created"  # "created" | "in_progress" | "completed" | "error"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


class InterviewSessionDocument(InterviewSession):
    """MongoDB document — same shape as InterviewSession."""

    pass


class CreateInterviewRequest(BaseModel):
    analysis_session_id: str
    job_index: int = 0


class InterviewWebhookPayload(BaseModel):
    """Vapi webhook payload — simplified."""

    message: dict
