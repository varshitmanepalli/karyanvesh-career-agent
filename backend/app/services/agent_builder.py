"""Google Cloud Agent Builder integration for the KaryAnvesh Career Agent.

This module wraps the career intelligence pipeline as a Vertex AI Agent Development
Kit (ADK) agent with named Tool definitions. When ``GOOGLE_CLOUD_PROJECT`` is set the
agent runs against the Vertex AI Reasoning Engine backend; otherwise it falls back to
the ``google-generativeai`` SDK so the same code path also works for local development
and CI without GCP credentials.

The tools defined here mirror the pipeline stages so that the Agent Builder runtime
sees a clean, declarative tool surface (parse_resume, run_ats, compute_score,
assess_displacement, generate_reskilling, query_mongodb_mcp, save_to_mongodb_mcp).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from ..config import settings
from ..models.analysis import (
    ATSResult,
    CareerScore,
    DisplacementRisk,
    ReskillingPlan,
)
from ..models.resume import ParsedResume
from .ats_service import run_ats_matching
from .career_score import compute_career_score
from .displacement import assess_displacement_risk
from .reskilling import generate_reskilling_plan
from .resume_parser import parse_resume

logger = logging.getLogger(__name__)


try:  # pragma: no cover - import shape varies across ADK versions
    from google.adk.agents import Agent as _ADKAgent  # type: ignore
    ADK_AVAILABLE = True
except Exception:  # pragma: no cover
    _ADKAgent = None  # type: ignore
    ADK_AVAILABLE = False


@dataclass
class Tool:
    """ADK-compatible tool descriptor.

    Mirrors the shape Google's Agent Development Kit uses to register tools:
    a stable ``name``, a natural-language ``description`` the agent reads to decide
    when to call it, a JSON-Schema-style ``parameters`` block, and the callable
    that implements it.
    """

    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., Any]

    async def invoke(self, **kwargs: Any) -> Any:
        result = self.func(**kwargs)
        if hasattr(result, "__await__"):
            return await result  # type: ignore[func-returns-value]
        return result


def tool_parse_resume(resume_bytes: bytes) -> Dict[str, Any]:
    """Extract structured fields from a resume PDF."""
    parsed = parse_resume(resume_bytes)
    return parsed.model_dump()


def tool_run_ats(parsed_resume: Dict[str, Any]) -> Dict[str, Any]:
    """Run TF-IDF ATS matching against the seeded job catalog."""
    parsed = ParsedResume.model_validate(parsed_resume)
    return run_ats_matching(parsed).model_dump()


def tool_compute_score(
    parsed_resume: Dict[str, Any], ats_result: Dict[str, Any]
) -> Dict[str, Any]:
    """Compute the 0-1000 career score from parsed resume + ATS result."""
    parsed = ParsedResume.model_validate(parsed_resume)
    ats = ATSResult.model_validate(ats_result)
    return compute_career_score(parsed, ats).model_dump()


def tool_assess_displacement(parsed_resume: Dict[str, Any]) -> Dict[str, Any]:
    """Estimate AI displacement risk for the candidate's current role."""
    parsed = ParsedResume.model_validate(parsed_resume)
    return assess_displacement_risk(parsed).model_dump()


def tool_generate_reskilling(
    parsed_resume: Dict[str, Any],
    ats_result: Dict[str, Any],
    displacement: Dict[str, Any],
) -> Dict[str, Any]:
    """Produce a personalised reskilling plan from the prior pipeline outputs."""
    parsed = ParsedResume.model_validate(parsed_resume)
    ats = ATSResult.model_validate(ats_result)
    risk = DisplacementRisk.model_validate(displacement)
    return generate_reskilling_plan(parsed, ats, risk).model_dump()


async def tool_query_mongodb_mcp(
    collection: str, query: Optional[Dict[str, Any]] = None, limit: int = 10
) -> List[Dict[str, Any]]:
    """Read documents from MongoDB. Uses the MCP client when configured, otherwise
    falls back to the Motor / in-memory client.
    """
    from .mongodb_mcp import get_mcp_client

    client = get_mcp_client()
    return await client.find(collection, query or {}, limit=limit)


async def tool_save_to_mongodb_mcp(
    collection: str, document: Dict[str, Any]
) -> str:
    """Write a document into MongoDB via MCP (or Motor fallback). Returns the id."""
    from .mongodb_mcp import get_mcp_client

    client = get_mcp_client()
    return await client.insert_one(collection, document)


def build_tools() -> List[Tool]:
    """Return all tool descriptors registered with the Agent Builder agent."""
    return [
        Tool(
            name="parse_resume",
            description="Parse a resume PDF into structured fields (name, skills, "
            "work history, education, years of experience).",
            parameters={
                "type": "object",
                "properties": {
                    "resume_bytes": {
                        "type": "string",
                        "description": "Raw PDF bytes of the resume.",
                    }
                },
                "required": ["resume_bytes"],
            },
            func=tool_parse_resume,
        ),
        Tool(
            name="run_ats",
            description="Run TF-IDF ATS matching of the parsed resume against the "
            "seeded job catalog and return the top job matches with scores.",
            parameters={
                "type": "object",
                "properties": {
                    "parsed_resume": {
                        "type": "object",
                        "description": "ParsedResume dict.",
                    }
                },
                "required": ["parsed_resume"],
            },
            func=tool_run_ats,
        ),
        Tool(
            name="compute_score",
            description="Compute the 0-1000 career score across the five dimensions "
            "given the parsed resume and the ATS result.",
            parameters={
                "type": "object",
                "properties": {
                    "parsed_resume": {"type": "object"},
                    "ats_result": {"type": "object"},
                },
                "required": ["parsed_resume", "ats_result"],
            },
            func=tool_compute_score,
        ),
        Tool(
            name="assess_displacement",
            description="Estimate AI displacement risk for the candidate's current "
            "role and return automation threats and protective skills.",
            parameters={
                "type": "object",
                "properties": {"parsed_resume": {"type": "object"}},
                "required": ["parsed_resume"],
            },
            func=tool_assess_displacement,
        ),
        Tool(
            name="generate_reskilling",
            description="Produce a personalised reskilling plan with learning paths "
            "and a 90-day action plan from the prior pipeline outputs.",
            parameters={
                "type": "object",
                "properties": {
                    "parsed_resume": {"type": "object"},
                    "ats_result": {"type": "object"},
                    "displacement": {"type": "object"},
                },
                "required": ["parsed_resume", "ats_result", "displacement"],
            },
            func=tool_generate_reskilling,
        ),
        Tool(
            name="query_mongodb_mcp",
            description="Read documents from a MongoDB collection via the MongoDB "
            "Atlas MCP server (or Motor fallback).",
            parameters={
                "type": "object",
                "properties": {
                    "collection": {"type": "string"},
                    "query": {"type": "object"},
                    "limit": {"type": "integer", "default": 10},
                },
                "required": ["collection"],
            },
            func=tool_query_mongodb_mcp,
        ),
        Tool(
            name="save_to_mongodb_mcp",
            description="Insert a document into a MongoDB collection via the MongoDB "
            "Atlas MCP server (or Motor fallback).",
            parameters={
                "type": "object",
                "properties": {
                    "collection": {"type": "string"},
                    "document": {"type": "object"},
                },
                "required": ["collection", "document"],
            },
            func=tool_save_to_mongodb_mcp,
        ),
    ]


SYSTEM_PROMPT = (
    "You are the KaryAnvesh Career Intelligence Agent. Given a candidate's resume, "
    "orchestrate a complete career analysis using your tools in order: "
    "1) parse_resume, 2) run_ats, 3) compute_score, 4) assess_displacement, "
    "5) generate_reskilling, 6) save_to_mongodb_mcp. Then return a structured "
    "CareerReport with an executive summary, top job matches, displacement risk, "
    "and a reskilling roadmap. Use only facts surfaced by your tools."
)


@dataclass
class GeminiCareerAgent:
    """Agent Builder-style agent that orchestrates the career pipeline.

    Backends:
      * Vertex AI (Reasoning Engine) when ``GOOGLE_CLOUD_PROJECT`` is set.
      * google-generativeai SDK for local/dev runs and tests.

    The agent exposes a stable ``run(resume_bytes, session_id)`` entrypoint that
    invokes the registered tools in order. The same agent object can also be
    handed to ``vertexai.preview.reasoning_engines.ReasoningEngine.create`` for
    cloud deployment (see ``backend/agent_deployment.py``).
    """

    model_name: str = "gemini-2.0-flash-exp"
    tools: List[Tool] = field(default_factory=build_tools)
    system_prompt: str = SYSTEM_PROMPT

    def __post_init__(self) -> None:
        self.project = settings.google_cloud_project
        self.location = settings.google_cloud_location
        self.use_vertex = bool(self.project)
        self._adk_agent: Optional[Any] = None
        if ADK_AVAILABLE:
            try:  # pragma: no cover - exact ADK shape depends on version
                self._adk_agent = _ADKAgent(
                    name="karyanvesh_career_agent",
                    model=self.model_name,
                    instruction=self.system_prompt,
                    description="KaryAnvesh Career Intelligence Agent",
                )
            except Exception as exc:  # pragma: no cover
                logger.info("ADK Agent init skipped (%s); using direct tools.", exc)
                self._adk_agent = None

    @property
    def backend(self) -> str:
        return "vertex_ai" if self.use_vertex else "gemini_direct"

    def tool(self, name: str) -> Tool:
        for t in self.tools:
            if t.name == name:
                return t
        raise KeyError(f"Tool not registered: {name}")

    async def run(
        self,
        resume_bytes: bytes,
        session_id: str,
    ) -> Dict[str, Any]:
        """Run the full pipeline by invoking the registered tools in sequence.

        This mirrors what an Agent Builder runtime would do when the LLM plans
        the tool sequence — we hard-code the order here for determinism and to
        keep the local fallback path identical to the deployed Reasoning Engine
        behavior.
        """
        parsed = await self.tool("parse_resume").invoke(resume_bytes=resume_bytes)
        ats = await self.tool("run_ats").invoke(parsed_resume=parsed)
        ats["session_id"] = session_id
        score = await self.tool("compute_score").invoke(
            parsed_resume=parsed, ats_result=ats
        )
        risk = await self.tool("assess_displacement").invoke(parsed_resume=parsed)
        plan = await self.tool("generate_reskilling").invoke(
            parsed_resume=parsed, ats_result=ats, displacement=risk
        )
        return {
            "session_id": session_id,
            "parsed": parsed,
            "ats": ats,
            "score": score,
            "risk": risk,
            "plan": plan,
            "backend": self.backend,
        }

    def synthesize_report(
        self,
        parsed: ParsedResume,
        ats: ATSResult,
        score: CareerScore,
        risk: DisplacementRisk,
        plan: ReskillingPlan,
    ) -> Optional[str]:
        """Ask Gemini (via Vertex AI when configured) to synthesise the markdown
        Career Intelligence Report. Returns None on failure so callers can fall
        back to a deterministic template.
        """
        try:
            if self.use_vertex:
                return self._synthesize_vertex(parsed, ats, score, risk, plan)
            return self._synthesize_genai(parsed, ats, score, risk, plan)
        except Exception as exc:  # pragma: no cover - network-dependent
            logger.warning("Report synthesis failed via %s: %s", self.backend, exc)
            return None

    def _build_context(
        self,
        parsed: ParsedResume,
        ats: ATSResult,
        score: CareerScore,
        risk: DisplacementRisk,
        plan: ReskillingPlan,
    ) -> Dict[str, Any]:
        return {
            "name": parsed.name,
            "current_title": parsed.current_title,
            "years_of_experience": parsed.years_of_experience,
            "skills": parsed.skills,
            "career_score": score.model_dump(),
            "ats_top_matches": [m.model_dump() for m in ats.top_matches],
            "displacement_risk": risk.model_dump(),
            "reskilling_plan": plan.model_dump(),
        }

    def _prompt(self, context: Dict[str, Any]) -> str:
        return (
            "You are a senior career coach. Write a comprehensive yet concise "
            "Career Intelligence Report in Markdown. Use headings, bullet lists, "
            "and a clear, encouraging tone. Include sections: Executive Summary, "
            "Career Score breakdown, ATS Job Matching, AI Displacement Risk, "
            "Reskilling Plan, 90-Day Plan, Closing thoughts. Base it entirely on "
            f"the JSON below; do not invent facts.\n\nDATA:\n{context}"
        )

    def _synthesize_genai(
        self,
        parsed: ParsedResume,
        ats: ATSResult,
        score: CareerScore,
        risk: DisplacementRisk,
        plan: ReskillingPlan,
    ) -> Optional[str]:
        if not settings.gemini_api_key:
            return None
        import google.generativeai as genai

        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel(self.model_name)
        context = self._build_context(parsed, ats, score, risk, plan)
        resp = model.generate_content(self._prompt(context))
        text = getattr(resp, "text", None) or str(resp)
        return text.strip() if text else None

    def _synthesize_vertex(  # pragma: no cover - requires GCP credentials
        self,
        parsed: ParsedResume,
        ats: ATSResult,
        score: CareerScore,
        risk: DisplacementRisk,
        plan: ReskillingPlan,
    ) -> Optional[str]:
        import vertexai
        from vertexai.generative_models import GenerativeModel

        vertexai.init(project=self.project, location=self.location)
        model = GenerativeModel(self.model_name)
        context = self._build_context(parsed, ats, score, risk, plan)
        resp = model.generate_content(self._prompt(context))
        text = getattr(resp, "text", None) or str(resp)
        return text.strip() if text else None


_default_agent: Optional[GeminiCareerAgent] = None


def get_agent() -> GeminiCareerAgent:
    """Return a process-wide GeminiCareerAgent instance."""
    global _default_agent
    if _default_agent is None:
        _default_agent = GeminiCareerAgent()
    return _default_agent
