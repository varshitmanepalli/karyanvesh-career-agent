"""Job description model."""

from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field


class JobDescription(BaseModel):
    title: str
    company: str
    location: str = "Remote"
    description: str
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    min_experience_years: int = 0
