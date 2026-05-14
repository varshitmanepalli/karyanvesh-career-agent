"""FastAPI app entry point for the KaryAnvesh Career Agent."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .database import connect, disconnect, seed_jobs_if_empty
from .routers import analysis, health, interview, report, resume

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect()
    try:
        inserted = await seed_jobs_if_empty()
        if inserted:
            logger.info("Seeded %d job descriptions.", inserted)
    except Exception as exc:  # pragma: no cover
        logger.warning("Could not seed jobs: %s", exc)
    yield
    await disconnect()


app = FastAPI(
    title="KaryAnvesh Career Agent",
    version=__version__,
    description="AI career intelligence agent — resume → ATS → score → risk → reskilling plan.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(resume.router)
app.include_router(analysis.router)
app.include_router(report.router)
app.include_router(interview.router)


@app.get("/")
async def root() -> dict:
    return {"name": "KaryAnvesh Career Agent", "version": __version__, "docs": "/docs"}
