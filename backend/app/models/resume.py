"""Resume-related Pydantic models."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class EducationEntry(BaseModel):
    degree: str = ""
    institution: str = ""
    year: Optional[int] = None


class WorkExperienceEntry(BaseModel):
    title: str = ""
    company: str = ""
    duration: str = ""
    responsibilities: List[str] = Field(default_factory=list)


class ParsedResume(BaseModel):
    """Structured representation of a parsed resume."""

    name: str = ""
    email: str = ""
    phone: str = ""
    current_title: str = ""
    years_of_experience: int = 0
    skills: List[str] = Field(default_factory=list)
    education: List[EducationEntry] = Field(default_factory=list)
    work_experience: List[WorkExperienceEntry] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    raw_text: str = ""


class ResumeDocument(BaseModel):
    """Database document storing a resume + its parsed form."""

    session_id: str
    filename: str
    parsed: ParsedResume
    status: str = "processing"
    created_at: datetime = Field(default_factory=datetime.utcnow)
