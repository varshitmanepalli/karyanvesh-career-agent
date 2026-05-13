"""Final Career Intelligence Report model."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from .analysis import CareerAnalysis
from .resume import ParsedResume


class CareerReport(BaseModel):
    session_id: str
    parsed_resume: ParsedResume
    analysis: CareerAnalysis
    markdown: str = ""
    status: str = "complete"
    created_at: datetime = Field(default_factory=datetime.utcnow)
