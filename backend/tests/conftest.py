"""Shared pytest fixtures + sample data."""

from __future__ import annotations

import fitz
import pytest

from app.models.resume import EducationEntry, ParsedResume, WorkExperienceEntry


@pytest.fixture
def sample_resume_text() -> str:
    return (
        "Jane Doe\njane.doe@example.com\n+1 (415) 555-0199\n\n"
        "Senior Software Engineer with 8 years of experience.\n"
        "Skills: Python, FastAPI, React, TypeScript, PostgreSQL, Docker, Kubernetes, AWS, Machine Learning, PyTorch.\n"
        "Experience: Senior Backend Engineer at Stripe (2019-Present).\n"
        " - Built payment APIs in Python\n - Designed PostgreSQL schemas\n - Led a team of 4 engineers\n"
        "Education: B.S. Computer Science, Stanford University, 2016.\n"
        "Certifications: AWS Solutions Architect.\n"
    )


@pytest.fixture
def sample_pdf_bytes(sample_resume_text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), sample_resume_text, fontsize=10)
    out = doc.tobytes()
    doc.close()
    return out


@pytest.fixture
def parsed_resume_full() -> ParsedResume:
    return ParsedResume(
        name="Jane Doe",
        email="jane.doe@example.com",
        phone="+1 415 555 0199",
        current_title="Senior Software Engineer",
        years_of_experience=8,
        skills=[
            "Python", "FastAPI", "React", "TypeScript", "PostgreSQL",
            "Docker", "Kubernetes", "AWS", "Machine Learning", "PyTorch",
        ],
        education=[EducationEntry(degree="B.S. Computer Science", institution="Stanford University", year=2016)],
        work_experience=[
            WorkExperienceEntry(
                title="Senior Backend Engineer",
                company="Stripe",
                duration="2019-Present",
                responsibilities=[
                    "Built payment APIs in Python",
                    "Designed PostgreSQL schemas",
                    "Led a team of 4 engineers",
                ],
            )
        ],
        certifications=["AWS Solutions Architect"],
        raw_text="Senior Software Engineer Python FastAPI PostgreSQL",
    )


@pytest.fixture
def parsed_resume_junior() -> ParsedResume:
    return ParsedResume(
        name="Alex Junior",
        email="alex@example.com",
        current_title="Junior Software Engineer",
        years_of_experience=1,
        skills=["Python", "Flask"],
        education=[EducationEntry(degree="Bachelor of Engineering", institution="State University", year=2024)],
        work_experience=[
            WorkExperienceEntry(
                title="Intern",
                company="SmallCo",
                duration="2023",
                responsibilities=["Wrote weekly reports", "Manual data entry"],
            )
        ],
        raw_text="Junior Software Engineer Python Flask",
    )
