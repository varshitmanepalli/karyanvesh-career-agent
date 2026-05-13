"""Health endpoint."""

from fastapi import APIRouter

from .. import __version__
from ..database import db

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "version": __version__,
        "db": "connected" if db.connected else "disconnected",
    }
