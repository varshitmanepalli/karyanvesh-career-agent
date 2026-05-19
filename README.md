# KaryAnvesh Career Agent

> Know your worth in the AI era. Upload your resume, get your Career Intelligence Score, ATS match analysis, AI displacement risk, and a personalized reskilling plan — in 60 seconds.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=next.js&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-47A248?logo=mongodb&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-2.0_Flash-4285F4?logo=google&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

Built for the [Rapid Agent Hackathon](https://rapid-agent.devpost.com) — MongoDB track.

## What it does

KaryAnvesh Career Agent is a standalone AI career intelligence tool. It ingests a PDF resume, runs it through a six-stage agentic pipeline orchestrated by Gemini, and outputs a comprehensive career report covering ATS alignment against 50 real job descriptions, a 0–1000 composite Career Score, AI displacement risk, and a 90-day reskilling plan with curated courses.

The agent is fully self-contained — every service has a deterministic fallback, so the whole pipeline runs end-to-end without any external API keys.

## Features

### 🎤 AI Mock Interviewer

After your career analysis, practice for your top-matched role with an AI voice interviewer.

- 5 targeted questions generated from your resume gaps + the matched job description (2 behavioural, 2 technical, 1 gap-based)
- Real-time voice conversation powered by [Vapi](https://vapi.ai) (WebRTC + Deepgram STT + PlayHT TTS) with Gemini as the LLM
- Per-answer scoring with keyword analysis and a 0–100 overall grade
- Text fallback mode — works fully offline when `VAPI_API_KEY` is unset

## Architecture

```
┌─────────────────────┐         ┌─────────────────────────────────────────┐
│  Next.js 15 (App)   │         │   FastAPI Backend (Python)              │
│                     │         │                                          │
│  /            → Hero│   HTTP  │  POST /api/resume/upload                 │
│  /upload    → Drop  │ ──────► │            │                             │
│  /results   → Dash  │  JSON   │            ▼                             │
│  /interview → Voice │         │  ┌──────────────────────────────────┐    │
└─────────────────────┘         │  │  Google Cloud Agent Builder      │    │
                                │  │  (Vertex AI Reasoning Engine)    │    │
                                │  │                                  │    │
                                │  │  Tools registered:               │    │
                                │  │    • parse_resume                │    │
                                │  │    • run_ats                     │    │
                                │  │    • compute_score               │    │
                                │  │    • assess_displacement         │    │
                                │  │    • generate_reskilling         │    │
                                │  │    • query_mongodb_mcp           │    │
                                │  │    • save_to_mongodb_mcp         │    │
                                │  └──────────────┬───────────────────┘    │
                                │                 │                        │
                                │      MCP / JSON-RPC 2.0 over stdio       │
                                │                 ▼                        │
                                │     ┌──────────────────────┐             │
                                │     │  MongoDB Atlas       │             │
                                │     │  MCP Server          │             │
                                │     │  resumes / jobs /    │             │
                                │     │  analyses / reports  │             │
                                │     │  interviews          │             │
                                │     └──────────────────────┘             │
                                └─────────────────────────────────────────┘
```

## Google Cloud Agent Builder

The career intelligence pipeline is wrapped as a Vertex AI Agent Development Kit
(ADK) agent in [`backend/app/services/agent_builder.py`](backend/app/services/agent_builder.py).
The `GeminiCareerAgent` class registers seven named `Tool` definitions — one per
pipeline stage plus two for MongoDB access — and orchestrates them in sequence.

Backends:

- **Vertex AI Reasoning Engine** — used when `GOOGLE_CLOUD_PROJECT` is set.
  Deploy to Agent Builder with
  [`backend/agent_deployment.py`](backend/agent_deployment.py):

  ```bash
  GOOGLE_CLOUD_PROJECT=my-proj \
  GOOGLE_CLOUD_LOCATION=us-central1 \
  python agent_deployment.py
  ```

- **Direct Gemini SDK** — automatic fallback when no GCP project is configured,
  so local development and CI continue to work without GCP credentials.

## MongoDB MCP Server

MongoDB access is mediated by a Model Context Protocol client
([`backend/app/services/mongodb_mcp.py`](backend/app/services/mongodb_mcp.py))
that speaks JSON-RPC 2.0 over stdio to the official
[`@mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-labs/mongodb-mcp-server).

To enable the MCP path:

```bash
# 1. Install Node.js (required for npx) — https://nodejs.org/
# 2. The MCP server is auto-started by the client via:
npx -y @mongodb-js/mongodb-mcp-server   # (the client does this for you)

# 3. Tell the backend to use it:
export USE_MONGODB_MCP=true
export MDB_MCP_CONNECTION_STRING="mongodb+srv://<user>:<pass>@<cluster>/career_agent"

uvicorn app.main:app --reload
```

`mcp_config.json` in the repo root mirrors the standard MCP client config shape
so the same server definition can be reused by any other MCP-aware tool.

When `USE_MONGODB_MCP=false` (the default) the client transparently falls back
to the bundled Motor / in-memory store, so the whole project still runs without
Node.js installed.

## Live Demo

_Coming soon — see the [deployment guide](backend/agent_deployment.py)._

## Quick Start

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # optional — works without keys
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:3000.

### Tests

```bash
cd backend && pytest tests/ -v
```

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `MONGODB_URI` | `mongodb://localhost:27017` | MongoDB connection string. Falls back to in-memory store. |
| `MONGODB_DB` | `career_agent` | Database name. |
| `GEMINI_API_KEY` | _empty_ | Optional. Enables LLM structuring and report synthesis. |
| `GOOGLE_CLOUD_PROJECT` | _empty_ | Set to switch the agent to the Vertex AI Reasoning Engine backend. |
| `GOOGLE_CLOUD_LOCATION` | `us-central1` | GCP region for Agent Builder. |
| `USE_MONGODB_MCP` | `false` | When `true`, MongoDB calls go through the MongoDB Atlas MCP server (requires Node.js). |
| `MDB_MCP_CONNECTION_STRING` | _empty_ | MongoDB connection string used by the MCP server (falls back to `MONGODB_URI`). |
| `ENVIRONMENT` | `development` | `development` / `production`. |
| `VAPI_API_KEY` | _empty_ | Optional. Enables the voice mock interviewer. When empty, the UI shows the text-only interview fallback. |
| `BACKEND_URL` | `http://localhost:8000` | Public backend URL used as the Vapi webhook target. Set this to the deployed Cloud Run URL in production. |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Frontend → backend base URL. |

## API Reference

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/resume/upload` | Upload a PDF; kicks off the pipeline. Returns `session_id`. |
| `GET` | `/api/analysis/{session_id}` | Structured analysis (ATS + score + risk + plan). 202 while processing. |
| `GET` | `/api/report/{session_id}` | Full Career Intelligence Report (markdown + structured). |
| `POST` | `/api/interview/create` | Create a mock interview for one of the user's top ATS matches. Returns the Vapi assistant config. |
| `GET` | `/api/interview/{session_id}` | Fetch a stored interview session and its transcript/scores. |
| `POST` | `/api/interview/webhook` | Vapi webhook — receives call-started, transcript, and call-ended events. |
| `POST` | `/api/interview/{session_id}/complete` | Submit a text-fallback transcript for scoring. |
| `GET` | `/health` | Liveness and DB status. |

## Hackathon Context

Built for [rapid-agent.devpost.com](https://rapid-agent.devpost.com) — MongoDB track. The reference stack is Gemini 2.0 Flash + Google Cloud Agent Builder + MongoDB Atlas, but the project gracefully degrades to deterministic fallbacks when credentials are absent so judges can run it locally with zero setup.

## License

MIT — see [LICENSE](./LICENSE).
