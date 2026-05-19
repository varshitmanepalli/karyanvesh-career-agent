# Contributing to KaryAnvesh Career Agent

Thanks for your interest! This project was built for the
[Google Cloud Rapid Agent Hackathon](https://rapid-agent.devpost.com)
(MongoDB partner track) and is open for issues, PRs, and forks.

## Development setup

```bash
git clone https://github.com/varshitmanepalli/karyanvesh-career-agent.git
cd karyanvesh-career-agent

# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000

# Frontend (in a second shell)
cd ../frontend
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:3000.

## Quality gates

Every PR must pass:

```bash
# Backend tests (currently 99 passing)
cd backend && python -m pytest tests/ -v

# Backend lint
python -m flake8 app/ --max-line-length=120 --extend-ignore=E203,W503

# Frontend build
cd ../frontend && npm run build
```

## Architecture overview

- `backend/app/services/agent_builder.py` — Google Cloud Agent Builder agent
  with the seven named tool definitions. Add new pipeline stages as new tools
  here.
- `backend/app/services/mongodb_mcp.py` — MongoDB Atlas MCP client (JSON-RPC
  2.0 over stdio). Falls back to the Motor / in-memory store automatically.
- `backend/agent_deployment.py` — one-shot script to deploy the agent to Vertex
  AI Reasoning Engine.

## Pull requests

- Keep PRs focused — one feature or fix per PR.
- Add or update tests for any behaviour change.
- Use conventional-commit-style messages (`feat(...)`, `fix(...)`, `docs(...)`).

## License

MIT — see [LICENSE](./LICENSE).
