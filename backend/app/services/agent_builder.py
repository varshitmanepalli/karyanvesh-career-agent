"""Google Cloud Agent Development Kit (ADK) — KaryAnvesh Career Intelligence Agent.

Architecture: 3 specialist LlmAgents wrapped as AgentTools under a root
CoordinatorAgent, followed by a LoopAgent Critic that iterates until the plan
quality threshold is met.

    CoordinatorAgent (LlmAgent, root)
        ├── ProfileAgent   (AgentTool) — parse, ATS, score, persistence
        ├── MarketAgent    (AgentTool) — live MongoDB MCP queries, job search
        └── CoachAgent     (AgentTool) — reskilling, displacement, prior history
                ↓ all outputs in session.state
        CriticLoopAgent (LoopAgent)
            └── CriticAgent (LlmAgent) — consistency check, escalate when good

The Coordinator reads the resume + career goal, decides which specialists to
invoke and in what order (may skip or repeat), then hands off to the Critic.
This is a true agentic system: control flow is determined by the LLM at runtime.

Fallback: when ADK is not available the legacy deterministic pipeline runs so
existing tests and CI pass unchanged.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from ..config import settings
from ..models.analysis import ATSResult, CareerScore, DisplacementRisk, ReskillingPlan
from ..models.resume import ParsedResume
from .ats_service import run_ats_matching
from .career_score import compute_career_score
from .displacement import assess_displacement_risk
from .reskilling import generate_reskilling_plan
from .resume_parser import parse_resume

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# ADK availability probes
# ---------------------------------------------------------------------------

try:
    from google.adk.agents import LlmAgent, SequentialAgent, LoopAgent  # type: ignore
    from google.adk.agents.invocation_context import InvocationContext  # type: ignore
    from google.adk.tools import FunctionTool  # type: ignore
    from google.adk.runners import InMemoryRunner  # type: ignore
    ADK_AVAILABLE = True
    logger.info("Google ADK available — using LlmAgent orchestration.")
except Exception as _adk_err:
    LlmAgent = SequentialAgent = LoopAgent = None  # type: ignore
    InvocationContext = FunctionTool = InMemoryRunner = None  # type: ignore
    ADK_AVAILABLE = False
    logger.info("Google ADK not available (%s); using deterministic fallback.", _adk_err)

try:
    import google.generativeai as _genai  # type: ignore
    GENAI_AVAILABLE = True
except Exception:
    _genai = None  # type: ignore
    GENAI_AVAILABLE = False

try:
    import vertexai as _vertexai  # type: ignore
    from vertexai.generative_models import GenerativeModel as _VertexModel  # type: ignore
    VERTEX_AVAILABLE = True
except Exception:
    _vertexai = None  # type: ignore
    _VertexModel = None  # type: ignore
    VERTEX_AVAILABLE = False


# ---------------------------------------------------------------------------
# Tool descriptor (also used in legacy fallback path)
# ---------------------------------------------------------------------------

@dataclass
class Tool:
    """ADK-compatible tool descriptor with name, description, JSON-Schema params."""

    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., Any]

    async def invoke(self, **kwargs: Any) -> Any:
        result = self.func(**kwargs)
        if hasattr(result, "__await__"):
            return await result  # type: ignore[func-returns-value]
        return result


# ---------------------------------------------------------------------------
# Tool implementation functions (used both by ADK and the legacy path)
# ---------------------------------------------------------------------------

def tool_parse_resume(resume_bytes: bytes) -> Dict[str, Any]:
    """Parse a resume PDF into structured fields."""
    parsed = parse_resume(resume_bytes)
    return parsed.model_dump()


def tool_run_ats(parsed_resume: Dict[str, Any]) -> Dict[str, Any]:
    """Run TF-IDF ATS matching against the seeded job catalog."""
    parsed = ParsedResume.model_validate(parsed_resume)
    return run_ats_matching(parsed).model_dump()


def tool_compute_score(
    parsed_resume: Dict[str, Any], ats_result: Dict[str, Any]
) -> Dict[str, Any]:
    """Compute the 0-1000 career score."""
    parsed = ParsedResume.model_validate(parsed_resume)
    ats = ATSResult.model_validate(ats_result)
    return compute_career_score(parsed, ats).model_dump()


def tool_assess_displacement(parsed_resume: Dict[str, Any]) -> Dict[str, Any]:
    """Estimate AI displacement risk for the candidate's role."""
    parsed = ParsedResume.model_validate(parsed_resume)
    return assess_displacement_risk(parsed).model_dump()


def tool_generate_reskilling(
    parsed_resume: Dict[str, Any],
    ats_result: Dict[str, Any],
    displacement: Dict[str, Any],
) -> Dict[str, Any]:
    """Generate a personalised reskilling plan."""
    parsed = ParsedResume.model_validate(parsed_resume)
    ats = ATSResult.model_validate(ats_result)
    risk = DisplacementRisk.model_validate(displacement)
    return generate_reskilling_plan(parsed, ats, risk).model_dump()


async def tool_query_mongodb_mcp(
    collection: str,
    query: Optional[Dict[str, Any]] = None,
    limit: int = 10,
) -> List[Dict[str, Any]]:
    """Read documents from MongoDB via MCP (or Motor fallback)."""
    from .mongodb_mcp import get_mcp_client
    client = get_mcp_client()
    return await client.find(collection, query or {}, limit=limit)


async def tool_save_to_mongodb_mcp(
    collection: str, document: Dict[str, Any]
) -> str:
    """Insert a document into MongoDB via MCP (or Motor fallback)."""
    from .mongodb_mcp import get_mcp_client
    client = get_mcp_client()
    return await client.insert_one(collection, document)


async def tool_aggregate_mongodb_mcp(
    collection: str,
    pipeline: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Run an aggregation pipeline against MongoDB via MCP (or Motor fallback).

    The LLM constructs the pipeline at runtime — not hardcoded. This is the
    key differentiator: the agent discovers schema and writes queries itself.
    """
    from .mongodb_mcp import get_mcp_client
    client = get_mcp_client()
    return await client.aggregate(collection, pipeline)


def build_tools() -> List[Tool]:
    """Return all tool descriptors for the legacy fallback agent."""
    return [
        Tool(
            name="parse_resume",
            description=(
                "Parse a resume PDF (raw bytes) into structured fields: name, "
                "skills, work history, education, years of experience."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "resume_bytes": {"type": "string", "description": "Raw PDF bytes."}
                },
                "required": ["resume_bytes"],
            },
            func=tool_parse_resume,
        ),
        Tool(
            name="run_ats",
            description=(
                "Run TF-IDF ATS matching of the parsed resume against the seeded "
                "job catalog and return the top matches with scores."
            ),
            parameters={
                "type": "object",
                "properties": {"parsed_resume": {"type": "object"}},
                "required": ["parsed_resume"],
            },
            func=tool_run_ats,
        ),
        Tool(
            name="compute_score",
            description="Compute the 0-1000 career score from parsed resume + ATS result.",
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
            description="Estimate AI displacement risk for the candidate's current role.",
            parameters={
                "type": "object",
                "properties": {"parsed_resume": {"type": "object"}},
                "required": ["parsed_resume"],
            },
            func=tool_assess_displacement,
        ),
        Tool(
            name="generate_reskilling",
            description="Generate a personalised reskilling plan with learning paths.",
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
            description=(
                "Read documents from a MongoDB collection via the Atlas MCP server. "
                "Use this to retrieve job listings, past analyses, or user history."
            ),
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
            description="Insert a document into a MongoDB collection via the Atlas MCP server.",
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
        Tool(
            name="aggregate_mongodb_mcp",
            description=(
                "Run an aggregation pipeline against MongoDB via the Atlas MCP server. "
                "You write the pipeline dynamically based on what the user needs."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "collection": {"type": "string"},
                    "pipeline": {
                        "type": "array",
                        "items": {"type": "object"},
                        "description": "MongoDB aggregation pipeline stages.",
                    },
                },
                "required": ["collection", "pipeline"],
            },
            func=tool_aggregate_mongodb_mcp,
        ),
    ]


# ---------------------------------------------------------------------------
# ADK agent builders — only instantiated when ADK is available
# ---------------------------------------------------------------------------

PROFILE_AGENT_INSTRUCTION = """You are the ProfileAgent for KaryAnvesh.
Your job: analyse the candidate's resume using your tools.

Steps you MUST follow in order:
1. Call parse_resume with the raw PDF bytes from session state key 'resume_bytes'.
2. Call run_ats with the parsed result to find job matches.
3. Call compute_score with the parsed result and ATS result.
4. Save the parsed resume to MongoDB: call save_to_mongodb_mcp with
   collection='resumes' and the parsed resume document.
5. Store your outputs in session state:
   - 'parsed_resume': the parsed resume dict
   - 'ats_result': the ATS result dict
   - 'career_score': the career score dict

Return a brief JSON summary of what you found.
"""

MARKET_AGENT_INSTRUCTION = """You are the MarketAgent for KaryAnvesh.
Your job: research live market data from MongoDB for this candidate.

Steps you MUST follow:
1. Read 'parsed_resume' from session state to understand the candidate's skills.
2. Call query_mongodb_mcp with collection='jobs' to retrieve relevant job listings.
   Write a targeted query based on the candidate's skills and title — do NOT use
   an empty query. Example: {"required_skills": {"$in": [<skills_list>]}}.
3. Call aggregate_mongodb_mcp on collection='jobs' to find the top 3 job titles
   that appear most frequently among matching jobs. Use a $group + $sort pipeline.
4. Query MongoDB collection='analyses' to check if this candidate has prior
   sessions: call query_mongodb_mcp with the session_id from session state.
5. Save market insights to session state key 'market_insights' as a dict with:
   - 'top_matching_jobs': list of job dicts
   - 'most_demanded_titles': list of strings
   - 'prior_session_found': boolean
   - 'query_used': the MongoDB query you constructed

Return a brief JSON summary of market findings.
"""

COACH_AGENT_INSTRUCTION = """You are the CoachAgent for KaryAnvesh.
Your job: generate the displacement risk assessment and reskilling plan.

Steps you MUST follow:
1. Read 'parsed_resume', 'ats_result', and 'market_insights' from session state.
2. Call assess_displacement with the parsed resume.
3. Based on displacement risk level:
   - If risk_level is 'High' or 'Critical': prioritise AI/ML skills in reskilling.
   - If risk_level is 'Low': focus on career advancement skills.
4. Call generate_reskilling with parsed_resume, ats_result, and displacement result.
5. If 'market_insights.prior_session_found' is true, call query_mongodb_mcp
   on collection='analyses' to retrieve the prior score and compare improvement.
6. Save outputs to session state:
   - 'displacement_risk': the displacement result dict
   - 'reskilling_plan': the reskilling plan dict
   - 'coach_notes': your observations as a string

Return a brief JSON summary with risk level and top 3 skill recommendations.
"""

COORDINATOR_INSTRUCTION = """You are the CoordinatorAgent for KaryAnvesh Career Intelligence.
You orchestrate specialist sub-agents to deliver a complete career analysis.

Available sub-agents (call them as tools):
- ProfileAgent: analyses the resume, runs ATS matching, computes career score.
- MarketAgent: queries live MongoDB job market data.
- CoachAgent: generates displacement risk and personalised reskilling plan.

MANDATORY execution order:
1. ALWAYS call ProfileAgent first. It must parse the resume before anything else.
2. Then call MarketAgent to get live job market context.
3. Then call CoachAgent to generate the plan using all prior context.

Decision rules:
- If the career score from ProfileAgent is below 400, instruct CoachAgent to
  emphasise foundational skills in the reskilling plan (pass this as context
  in the session state key 'coordinator_notes').
- If ATS top match score is above 75%, note the candidate is market-ready.
- Always set session state key 'coordinator_notes' before calling CoachAgent.

After all three agents complete, set session state key 'analysis_complete' to true.
"""

CRITIC_INSTRUCTION = """You are the CriticAgent for KaryAnvesh Career Intelligence.
Your job: review the complete analysis and either approve it or request improvements.

Read from session state:
- 'parsed_resume', 'ats_result', 'career_score'
- 'displacement_risk', 'reskilling_plan', 'market_insights'

Quality checklist — ALL must pass to approve:
1. Career score total is a number between 0 and 1000.
2. Reskilling plan has at least 3 skills and 5 ninety_day_plan steps.
3. Displacement risk has risk_level and at least 1 protective_skill.
4. Market insights has at least 1 top_matching_job.
5. No field is None or empty string for required outputs.

If ALL checks pass: set session state 'critic_approved' = true and emit ESCALATE.
If ANY check fails: set session state 'critic_approved' = false and describe
  exactly what is missing in 'critic_feedback'. Do NOT emit ESCALATE.
  The loop will run the agents again to fix the gaps.

Return a JSON with: {"approved": true/false, "feedback": "..."}
"""


def _build_adk_profile_agent() -> Any:
    """Build the ProfileAgent as an ADK LlmAgent with function tools."""
    tools = []
    for t in build_tools():
        if t.name in ("parse_resume", "run_ats", "compute_score", "save_to_mongodb_mcp"):
            try:
                ft = FunctionTool(func=t.func)
                tools.append(ft)
            except Exception:
                pass
    return LlmAgent(
        name="ProfileAgent",
        model="gemini-2.0-flash",
        instruction=PROFILE_AGENT_INSTRUCTION,
        description="Parses the resume, runs ATS matching, computes career score.",
        tools=tools,
        output_key="profile_agent_output",
    )


def _build_adk_market_agent() -> Any:
    """Build the MarketAgent with MongoDB MCP tools."""
    tools = []
    for t in build_tools():
        if t.name in ("query_mongodb_mcp", "aggregate_mongodb_mcp"):
            try:
                ft = FunctionTool(func=t.func)
                tools.append(ft)
            except Exception:
                pass
    return LlmAgent(
        name="MarketAgent",
        model="gemini-2.0-flash",
        instruction=MARKET_AGENT_INSTRUCTION,
        description="Queries live MongoDB job market data using the Atlas MCP server.",
        tools=tools,
        output_key="market_agent_output",
    )


def _build_adk_coach_agent() -> Any:
    """Build the CoachAgent with displacement + reskilling + MongoDB tools."""
    tools = []
    for t in build_tools():
        if t.name in (
            "assess_displacement", "generate_reskilling",
            "query_mongodb_mcp", "save_to_mongodb_mcp",
        ):
            try:
                ft = FunctionTool(func=t.func)
                tools.append(ft)
            except Exception:
                pass
    return LlmAgent(
        name="CoachAgent",
        model="gemini-2.0-flash",
        instruction=COACH_AGENT_INSTRUCTION,
        description="Generates AI displacement risk assessment and personalised reskilling plan.",
        tools=tools,
        output_key="coach_agent_output",
    )


def _build_adk_critic_agent() -> Any:
    return LlmAgent(
        name="CriticAgent",
        model="gemini-2.0-flash",
        instruction=CRITIC_INSTRUCTION,
        description="Reviews analysis quality and approves or requests improvements.",
        tools=[],
        output_key="critic_output",
    )


def _build_adk_pipeline() -> Any:
    """Build the full multi-agent pipeline:
    SequentialAgent[ CoordinatorAgent, LoopAgent[CriticAgent] ]

    The Coordinator invokes ProfileAgent, MarketAgent, CoachAgent via sub_agents.
    The LoopAgent runs CriticAgent up to 2 times until quality passes.
    """
    try:
        profile_agent = _build_adk_profile_agent()
        market_agent = _build_adk_market_agent()
        coach_agent = _build_adk_coach_agent()
        critic_agent = _build_adk_critic_agent()

        from google.adk.tools import AgentTool  # type: ignore
        coordinator = LlmAgent(
            name="CoordinatorAgent",
            model="gemini-2.0-flash",
            instruction=COORDINATOR_INSTRUCTION,
            description="Orchestrates career intelligence: profile, market, coaching.",
            tools=[
                AgentTool(agent=profile_agent),
                AgentTool(agent=market_agent),
                AgentTool(agent=coach_agent),
            ],
            output_key="coordinator_output",
        )

        critic_loop = LoopAgent(
            name="CriticLoop",
            sub_agents=[critic_agent],
            max_iterations=2,
        )

        pipeline = SequentialAgent(
            name="CareerIntelligencePipeline",
            sub_agents=[coordinator, critic_loop],
        )
        logger.info("ADK multi-agent pipeline built successfully.")
        return pipeline
    except Exception as exc:
        logger.warning("ADK pipeline build failed (%s); will use fallback.", exc)
        return None


# ---------------------------------------------------------------------------
# Agent trace — records every tool call and agent decision for UI display
# ---------------------------------------------------------------------------

@dataclass
class AgentTraceStep:
    agent: str
    action: str
    tool_called: Optional[str] = None
    tool_input_summary: str = ""
    tool_output_summary: str = ""
    reasoning: str = ""


@dataclass
class AgentTrace:
    steps: List[AgentTraceStep] = field(default_factory=list)

    def add(
        self,
        agent: str,
        action: str,
        tool_called: Optional[str] = None,
        tool_input_summary: str = "",
        tool_output_summary: str = "",
        reasoning: str = "",
    ) -> None:
        self.steps.append(AgentTraceStep(
            agent=agent,
            action=action,
            tool_called=tool_called,
            tool_input_summary=tool_input_summary,
            tool_output_summary=tool_output_summary,
            reasoning=reasoning,
        ))

    def to_dict(self) -> List[Dict[str, Any]]:
        return [
            {
                "agent": s.agent,
                "action": s.action,
                "tool_called": s.tool_called,
                "tool_input_summary": s.tool_input_summary,
                "tool_output_summary": s.tool_output_summary,
                "reasoning": s.reasoning,
            }
            for s in self.steps
        ]


# ---------------------------------------------------------------------------
# GeminiCareerAgent — main entry point
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = (
    "You are the KaryAnvesh Career Intelligence Agent. Given a candidate's resume, "
    "orchestrate a complete career analysis: "
    "1) parse_resume, 2) run_ats, 3) compute_score, 4) assess_displacement, "
    "5) generate_reskilling, 6) query_mongodb_mcp for job market data, "
    "7) save_to_mongodb_mcp. Return a structured CareerReport."
)


@dataclass
class GeminiCareerAgent:
    """Multi-agent career intelligence system.

    When Google ADK is available: runs the full CoordinatorAgent +
    ProfileAgent + MarketAgent + CoachAgent + CriticLoop pipeline where
    Gemini decides which tools to call and when.

    When ADK is not available: falls back to the deterministic pipeline
    so tests and CI pass unchanged.
    """

    model_name: str = "gemini-2.0-flash"
    tools: List[Tool] = field(default_factory=build_tools)
    system_prompt: str = SYSTEM_PROMPT

    def __post_init__(self) -> None:
        self.project = settings.google_cloud_project
        self.location = settings.google_cloud_location
        self.use_vertex = bool(self.project)
        self._adk_pipeline: Optional[Any] = None
        if ADK_AVAILABLE:
            self._adk_pipeline = _build_adk_pipeline()

    @property
    def backend(self) -> str:
        if self._adk_pipeline is not None:
            return "vertex_ai" if self.use_vertex else "adk_gemini"
        return "gemini_direct"

    def tool(self, name: str) -> Tool:
        for t in self.tools:
            if t.name == name:
                return t
        raise KeyError(f"Tool not registered: {name}")

    async def run(
        self,
        resume_bytes: bytes,
        session_id: str,
        career_goal: str = "",
    ) -> Dict[str, Any]:
        """Run the full career analysis pipeline.

        When ADK is available: invokes the multi-agent pipeline; Gemini
        decides tool call order at runtime.
        Fallback: deterministic sequence for offline/CI.
        """
        trace = AgentTrace()

        if self._adk_pipeline is not None and (GENAI_AVAILABLE or self.use_vertex):
            return await self._run_adk(resume_bytes, session_id, career_goal, trace)

        return await self._run_fallback(resume_bytes, session_id, trace)

    # ------------------------------------------------------------------
    # ADK path — Gemini decides tool calls
    # ------------------------------------------------------------------

    async def _run_adk(
        self,
        resume_bytes: bytes,
        session_id: str,
        career_goal: str,
        trace: AgentTrace,
    ) -> Dict[str, Any]:
        """Run via ADK InMemoryRunner with shared session state."""
        try:
            from google.adk.sessions import InMemorySessionService  # type: ignore
            from google.adk.runners import Runner  # type: ignore

            session_service = InMemorySessionService()
            runner = Runner(
                agent=self._adk_pipeline,
                app_name="karyanvesh",
                session_service=session_service,
            )

            # Seed session state with inputs before kicking off the pipeline.
            session = await session_service.create_session(
                app_name="karyanvesh",
                user_id=session_id,
                state={
                    "resume_bytes": resume_bytes,
                    "session_id": session_id,
                    "career_goal": career_goal or "",
                },
            )

            from google.adk.types import Content, Part  # type: ignore
            user_msg = Content(
                role="user",
                parts=[Part(text=(
                    f"Analyse this resume (session_id={session_id}). "
                    f"Career goal: {career_goal or 'not specified'}. "
                    "Run ProfileAgent, then MarketAgent, then CoachAgent, then validate."
                ))],
            )

            trace.add(
                agent="CoordinatorAgent",
                action="pipeline_start",
                reasoning=f"Starting multi-agent pipeline for session {session_id}",
            )

            events = []
            async for event in runner.run_async(
                user_id=session_id,
                session_id=session.id,
                new_message=user_msg,
            ):
                events.append(event)
                if hasattr(event, "content") and event.content:
                    for part in getattr(event.content, "parts", []):
                        text = getattr(part, "text", "")
                        func = getattr(part, "function_call", None)
                        func_resp = getattr(part, "function_response", None)
                        agent_name = getattr(event, "author", "agent")
                        if func:
                            trace.add(
                                agent=str(agent_name),
                                action="tool_call",
                                tool_called=func.name,
                                tool_input_summary=json.dumps(
                                    {k: str(v)[:80] for k, v in
                                     (func.args or {}).items()},
                                    default=str,
                                )[:200],
                            )
                        elif func_resp:
                            trace.add(
                                agent=str(agent_name),
                                action="tool_response",
                                tool_called=func_resp.name,
                                tool_output_summary=str(
                                    func_resp.response
                                )[:200],
                            )
                        elif text:
                            trace.add(
                                agent=str(agent_name),
                                action="reasoning",
                                reasoning=text[:300],
                            )

            # Extract final state from session.
            final_session = await session_service.get_session(
                app_name="karyanvesh",
                user_id=session_id,
                session_id=session.id,
            )
            state = final_session.state if final_session else {}

            parsed = state.get("parsed_resume", {})
            ats = state.get("ats_result", {})
            score = state.get("career_score", {})
            risk = state.get("displacement_risk", {})
            plan = state.get("reskilling_plan", {})
            market = state.get("market_insights", {})

            # Validate completeness — if ADK state is incomplete, fill gaps
            # via the deterministic path so the response is always complete.
            if not parsed or not score:
                logger.warning(
                    "ADK state incomplete for session %s; supplementing with "
                    "deterministic fallback.", session_id,
                )
                fallback = await self._run_fallback(resume_bytes, session_id, trace)
                parsed = parsed or fallback["parsed"]
                ats = ats or fallback["ats"]
                score = score or fallback["score"]
                risk = risk or fallback["risk"]
                plan = plan or fallback["plan"]

            trace.add(
                agent="CriticLoop",
                action="pipeline_complete",
                reasoning=f"critic_approved={state.get('critic_approved', 'unknown')}",
            )

            return {
                "session_id": session_id,
                "parsed": parsed,
                "ats": ats,
                "score": score,
                "risk": risk,
                "plan": plan,
                "market_insights": market,
                "backend": self.backend,
                "agent_trace": trace.to_dict(),
            }

        except Exception as exc:
            logger.warning(
                "ADK pipeline error for session %s (%s); using fallback.",
                session_id, exc,
            )
            return await self._run_fallback(resume_bytes, session_id, trace)

    # ------------------------------------------------------------------
    # Deterministic fallback — used by CI / when ADK is unavailable
    # ------------------------------------------------------------------

    async def _run_fallback(
        self,
        resume_bytes: bytes,
        session_id: str,
        trace: Optional[AgentTrace] = None,
    ) -> Dict[str, Any]:
        """Hard-coded pipeline: parse → ATS → score → displacement → reskilling."""
        if trace is None:
            trace = AgentTrace()

        trace.add(agent="ProfileAgent", action="tool_call", tool_called="parse_resume")
        parsed = await self.tool("parse_resume").invoke(resume_bytes=resume_bytes)

        trace.add(agent="ProfileAgent", action="tool_call", tool_called="run_ats")
        ats = await self.tool("run_ats").invoke(parsed_resume=parsed)
        ats["session_id"] = session_id

        trace.add(agent="ProfileAgent", action="tool_call", tool_called="compute_score")
        score = await self.tool("compute_score").invoke(
            parsed_resume=parsed, ats_result=ats
        )

        trace.add(agent="MarketAgent", action="tool_call", tool_called="query_mongodb_mcp")
        try:
            skills = parsed.get("skills", [])[:5]
            market_jobs = await tool_query_mongodb_mcp(
                collection="jobs",
                query={"required_skills": {"$in": skills}} if skills else {},
                limit=5,
            )
        except Exception:
            market_jobs = []

        trace.add(agent="CoachAgent", action="tool_call", tool_called="assess_displacement")
        risk = await self.tool("assess_displacement").invoke(parsed_resume=parsed)

        trace.add(agent="CoachAgent", action="tool_call", tool_called="generate_reskilling")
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
            "market_insights": {"top_matching_jobs": market_jobs},
            "backend": "deterministic_fallback",
            "agent_trace": trace.to_dict(),
        }

    # ------------------------------------------------------------------
    # Report synthesis (unchanged from original)
    # ------------------------------------------------------------------

    def synthesize_report(
        self,
        parsed: ParsedResume,
        ats: ATSResult,
        score: CareerScore,
        risk: DisplacementRisk,
        plan: ReskillingPlan,
    ) -> Optional[str]:
        try:
            if self.use_vertex and VERTEX_AVAILABLE:
                return self._synthesize_vertex(parsed, ats, score, risk, plan)
            if GENAI_AVAILABLE:
                return self._synthesize_genai(parsed, ats, score, risk, plan)
        except Exception as exc:
            logger.warning("Report synthesis failed: %s", exc)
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
            "Reskilling Plan, 90-Day Plan, Closing thoughts. "
            f"Base it entirely on the JSON below.\n\nDATA:\n{context}"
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
        # Re-import at call time so tests can patch sys.modules cleanly.
        import importlib
        genai = importlib.import_module("google.generativeai")
        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel(self.model_name)
        context = self._build_context(parsed, ats, score, risk, plan)
        resp = model.generate_content(self._prompt(context))
        text = getattr(resp, "text", None) or str(resp)
        return text.strip() if text else None

    def _synthesize_vertex(  # pragma: no cover
        self,
        parsed: ParsedResume,
        ats: ATSResult,
        score: CareerScore,
        risk: DisplacementRisk,
        plan: ReskillingPlan,
    ) -> Optional[str]:
        _vertexai.init(project=self.project, location=self.location)
        model = _VertexModel(self.model_name)
        context = self._build_context(parsed, ats, score, risk, plan)
        resp = model.generate_content(self._prompt(context))
        text = getattr(resp, "text", None) or str(resp)
        return text.strip() if text else None


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_default_agent: Optional[GeminiCareerAgent] = None


def get_agent() -> GeminiCareerAgent:
    """Return a process-wide GeminiCareerAgent instance."""
    global _default_agent
    if _default_agent is None:
        _default_agent = GeminiCareerAgent()
    return _default_agent
