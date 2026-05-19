"""Deploy the KaryAnvesh Career Agent to Vertex AI Reasoning Engine (Agent Builder).

Usage:
    GOOGLE_CLOUD_PROJECT=my-project \\
    GOOGLE_CLOUD_LOCATION=us-central1 \\
    python agent_deployment.py

The script wraps the local :class:`GeminiCareerAgent` and registers it as a
Reasoning Engine via the ``vertexai.preview.reasoning_engines`` API. After
deployment, the agent is callable as a Google Cloud Agent Builder service with
the tool surface defined in :mod:`app.services.agent_builder`.
"""

from __future__ import annotations

import os
import sys


def main() -> int:
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    if not project:
        print("ERROR: GOOGLE_CLOUD_PROJECT must be set.", file=sys.stderr)
        return 1

    try:
        import vertexai
        from vertexai.preview import reasoning_engines
    except ImportError as exc:
        print(f"ERROR: vertexai SDK not installed ({exc}).", file=sys.stderr)
        print("Install with: pip install 'google-cloud-aiplatform[reasoning_engines]'")
        return 1

    from app.services.agent_builder import GeminiCareerAgent, build_tools

    vertexai.init(project=project, location=location)

    agent = GeminiCareerAgent()
    tools = build_tools()

    print(f"Deploying agent '{agent.model_name}' with {len(tools)} tools:")
    for t in tools:
        print(f"  - {t.name}: {t.description[:70]}...")

    engine = reasoning_engines.ReasoningEngine.create(
        agent,
        requirements=[
            "fastapi",
            "google-generativeai",
            "google-cloud-aiplatform>=1.71.0",
            "google-adk>=1.0.0",
            "motor",
            "pymongo",
            "pydantic>=2",
            "scikit-learn",
            "PyMuPDF",
        ],
        display_name="KaryAnvesh Career Agent",
        description=(
            "AI career intelligence agent — resume parsing, ATS matching, career "
            "scoring, displacement risk, and personalised reskilling plans."
        ),
        extra_packages=["./app"],
    )

    print("\nDeployed Reasoning Engine resource name:")
    print(f"  {engine.resource_name}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
