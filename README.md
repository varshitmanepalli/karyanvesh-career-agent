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

## Architecture

```
┌─────────────────────┐         ┌──────────────────────────────────────┐
│  Next.js 15 (App)   │         │   FastAPI Backend (Python 3.13)      │
│                     │         │                                       │
│  /            → Hero│   HTTP  │  POST /api/resume/upload              │
│  /upload    → Drop  │ ──────► │     ├─ resume_parser  (PyMuPDF+LLM)   │
│  /results   → Dash  │  JSON   │     ├─ ats_service    (TF-IDF cosine) │
│                     │         │     ├─ career_score   (5-dim 0-1000)  │
└─────────────────────┘         │     ├─ displacement   (risk index)    │
                                │     ├─ reskilling     (course paths)  │
                                │     └─ gemini_agent   (orchestrate)   │
                                │                                       │
                                │  GET /api/analysis/{session_id}       │
                                │  GET /api/report/{session_id}         │
                                └──────────────┬───────────────────────┘
                                               │
                                               ▼
                                    ┌──────────────────────┐
                                    │  MongoDB Atlas       │
                                    │  resumes / jobs /    │
                                    │  analyses / reports  │
                                    └──────────────────────┘
```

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
| `GOOGLE_CLOUD_PROJECT` | _empty_ | Optional. For Agent Builder integration. |
| `GOOGLE_CLOUD_LOCATION` | `us-central1` | GCP region. |
| `ENVIRONMENT` | `development` | `development` / `production`. |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Frontend → backend base URL. |

## API Reference

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/resume/upload` | Upload a PDF; kicks off the pipeline. Returns `session_id`. |
| `GET` | `/api/analysis/{session_id}` | Structured analysis (ATS + score + risk + plan). 202 while processing. |
| `GET` | `/api/report/{session_id}` | Full Career Intelligence Report (markdown + structured). |
| `GET` | `/health` | Liveness and DB status. |

## Hackathon Context

Built for [rapid-agent.devpost.com](https://rapid-agent.devpost.com) — MongoDB track. The reference stack is Gemini 2.0 Flash + Google Cloud Agent Builder + MongoDB Atlas, but the project gracefully degrades to deterministic fallbacks when credentials are absent so judges can run it locally with zero setup.

## License

MIT — see [LICENSE](./LICENSE).
