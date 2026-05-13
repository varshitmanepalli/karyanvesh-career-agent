"""Resume parser — PDF text extraction + Gemini structuring with deterministic fallback.

The fallback path uses regexes and a small skills lexicon, so the service still produces
useful output without a GEMINI_API_KEY.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Iterable, List, Optional

import fitz  # PyMuPDF

from ..config import settings
from ..models.resume import EducationEntry, ParsedResume, WorkExperienceEntry

logger = logging.getLogger(__name__)


# Curated lexicon used by the regex fallback. Keep it broad — ATS uses it too.
SKILLS_LEXICON: List[str] = [
    "Python", "Java", "JavaScript", "TypeScript", "Go", "Rust", "C++", "C#", "Ruby", "Scala",
    "Kotlin", "Swift", "PHP", "R", "MATLAB", "Bash", "Shell",
    "React", "Next.js", "Vue", "Angular", "Svelte", "Node.js", "Express", "Tailwind CSS",
    "HTML", "CSS", "Webpack", "Vite", "GraphQL", "REST APIs", "tRPC",
    "Django", "Flask", "FastAPI", "Spring", "Ruby on Rails", "Laravel",
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "Cassandra", "DynamoDB", "Elasticsearch",
    "SQL", "NoSQL", "Snowflake", "BigQuery", "Databricks", "Spark", "Hadoop", "Kafka", "Flink",
    "Airflow", "dbt", "Delta Lake",
    "AWS", "GCP", "Azure", "Docker", "Kubernetes", "Terraform", "Ansible", "Helm",
    "CI/CD", "Jenkins", "GitHub Actions", "GitLab CI", "Linux", "Bash",
    "Prometheus", "Grafana", "Datadog", "Splunk", "OpenTelemetry",
    "Machine Learning", "Deep Learning", "PyTorch", "TensorFlow", "scikit-learn", "Pandas",
    "NumPy", "Jupyter", "MLflow", "Hugging Face", "Transformers", "LangChain", "LLMs",
    "Computer Vision", "NLP", "Reinforcement Learning", "AI/ML", "Statistics", "A/B Testing",
    "Causal Inference",
    "Security", "Cryptography", "OWASP", "Pentesting", "Threat Modeling", "SIEM",
    "Incident Response",
    "Product Management", "Roadmapping", "Stakeholder Management", "Leadership", "Strategy",
    "User Research", "Analytics", "Communication", "Architecture", "Distributed Systems",
    "Compliance", "Data Modeling",
]


_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(\+?\d[\d\-\s().]{7,}\d)")
_YEARS_RE = re.compile(r"(\d+)\s*\+?\s*(?:years|yrs)\b", re.IGNORECASE)
_TITLE_HINT_RE = re.compile(
    r"\b(Senior|Staff|Principal|Lead|Junior|Associate)?\s*"
    r"(Software\s+Engineer|Backend\s+Engineer|Frontend\s+Engineer|Full\s*Stack\s+Engineer|"
    r"Data\s+Scientist|Data\s+Engineer|ML\s+Engineer|Machine\s+Learning\s+Engineer|"
    r"DevOps\s+Engineer|SRE|Site\s+Reliability\s+Engineer|Cloud\s+Architect|"
    r"Security\s+Engineer|Product\s+Manager|LLM\s+Engineer|Platform\s+Engineer)\b",
    re.IGNORECASE,
)


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Pull plain text out of a PDF byte payload."""
    if not pdf_bytes:
        return ""
    chunks: List[str] = []
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        for page in doc:
            chunks.append(page.get_text("text"))
    return "\n".join(chunks).strip()


def _find_email(text: str) -> str:
    m = _EMAIL_RE.search(text)
    return m.group(0) if m else ""


def _find_phone(text: str) -> str:
    m = _PHONE_RE.search(text)
    return (m.group(0).strip() if m else "")


def _find_years(text: str) -> int:
    matches = _YEARS_RE.findall(text)
    if not matches:
        return 0
    try:
        return max(int(x) for x in matches)
    except ValueError:
        return 0


def _find_current_title(text: str) -> str:
    m = _TITLE_HINT_RE.search(text)
    if not m:
        return ""
    return " ".join(part for part in m.groups() if part).strip()


def _find_skills(text: str, lexicon: Iterable[str] = SKILLS_LEXICON) -> List[str]:
    found: List[str] = []
    lower = text.lower()
    for skill in lexicon:
        # Word-boundary-ish match, case-insensitive.
        needle = skill.lower()
        if needle in lower and skill not in found:
            found.append(skill)
    return found


def _find_name(text: str) -> str:
    """Heuristic: assume the first non-empty line is the candidate's name."""
    for line in text.splitlines():
        candidate = line.strip()
        if not candidate:
            continue
        if _EMAIL_RE.search(candidate) or _PHONE_RE.search(candidate):
            continue
        if len(candidate.split()) <= 5 and len(candidate) <= 60:
            return candidate
        return candidate.split(",")[0]
    return ""


def fallback_parse(text: str) -> ParsedResume:
    """Deterministic parser used when Gemini is unavailable."""
    return ParsedResume(
        name=_find_name(text),
        email=_find_email(text),
        phone=_find_phone(text),
        current_title=_find_current_title(text),
        years_of_experience=_find_years(text),
        skills=_find_skills(text),
        education=[],
        work_experience=[],
        certifications=[],
        raw_text=text,
    )


def _gemini_available() -> bool:
    return bool(settings.gemini_api_key)


def _gemini_structure(text: str) -> Optional[ParsedResume]:
    """Call Gemini to extract a structured resume from raw text.

    Returns None on any failure so callers can fall back deterministically.
    """
    try:
        import google.generativeai as genai  # local import; optional dep at runtime
    except ImportError:  # pragma: no cover
        return None

    try:
        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel("gemini-2.0-flash-exp")
        prompt = (
            "Extract structured information from the following resume text. "
            "Return STRICT JSON with keys: name, email, phone, current_title, "
            "years_of_experience (integer), skills (list of strings), "
            "education (list of {degree, institution, year}), "
            "work_experience (list of {title, company, duration, responsibilities (list)}), "
            "certifications (list of strings). No prose, only JSON.\n\n"
            f"RESUME TEXT:\n{text[:12000]}"
        )
        resp = model.generate_content(prompt)
        payload = _extract_json(resp.text if hasattr(resp, "text") else str(resp))
        if not payload:
            return None
        return ParsedResume(
            name=payload.get("name", ""),
            email=payload.get("email", ""),
            phone=payload.get("phone", ""),
            current_title=payload.get("current_title", ""),
            years_of_experience=int(payload.get("years_of_experience", 0) or 0),
            skills=list(payload.get("skills", []) or []),
            education=[EducationEntry(**e) for e in payload.get("education", []) or []],
            work_experience=[
                WorkExperienceEntry(**w) for w in payload.get("work_experience", []) or []
            ],
            certifications=list(payload.get("certifications", []) or []),
            raw_text=text,
        )
    except Exception as exc:  # pragma: no cover - depends on external service
        logger.warning("Gemini structuring failed: %s", exc)
        return None


def _extract_json(blob: str) -> Optional[dict]:
    if not blob:
        return None
    # Strip code fences if present
    blob = blob.strip()
    if blob.startswith("```"):
        blob = re.sub(r"^```[a-zA-Z]*\n", "", blob)
        blob = blob.rstrip("`").rstrip().rstrip("`").rstrip()
        blob = blob.replace("```", "")
    start = blob.find("{")
    end = blob.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        return json.loads(blob[start:end + 1])
    except json.JSONDecodeError:
        return None


def parse_resume(pdf_bytes: bytes) -> ParsedResume:
    """Public entry point. Extracts text then structures it (LLM if available, regex otherwise)."""
    text = extract_text_from_pdf(pdf_bytes)
    if not text:
        return ParsedResume()

    if _gemini_available():
        result = _gemini_structure(text)
        if result is not None:
            return result

    return fallback_parse(text)
