"""MongoDB connection layer with an in-memory fallback for offline use."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import PyMongoError

from .config import settings

logger = logging.getLogger(__name__)


class InMemoryCollection:
    """Tiny async-compatible mongo-ish collection for offline tests/demo."""

    def __init__(self) -> None:
        self._docs: List[Dict[str, Any]] = []

    async def insert_one(self, doc: Dict[str, Any]) -> Any:
        self._docs.append(dict(doc))

        class _Result:
            inserted_id = doc.get("_id") or doc.get("session_id")

        return _Result()

    async def insert_many(self, docs: List[Dict[str, Any]]) -> Any:
        for d in docs:
            self._docs.append(dict(d))

        class _Result:
            inserted_ids = [d.get("_id") or d.get("session_id") for d in docs]

        return _Result()

    async def find_one(self, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        for d in self._docs:
            if all(d.get(k) == v for k, v in query.items()):
                return dict(d)
        return None

    async def update_one(self, query: Dict[str, Any], update: Dict[str, Any], upsert: bool = False) -> Any:
        set_part = update.get("$set", {})
        for d in self._docs:
            if all(d.get(k) == v for k, v in query.items()):
                d.update(set_part)

                class _Res:
                    matched_count = 1
                    modified_count = 1

                return _Res()
        if upsert:
            merged = {**query, **set_part}
            self._docs.append(merged)

        class _Res:
            matched_count = 0
            modified_count = 0

        return _Res()

    def find(self, query: Optional[Dict[str, Any]] = None) -> "InMemoryCursor":
        query = query or {}
        matched = [
            dict(d) for d in self._docs if all(d.get(k) == v for k, v in query.items())
        ]
        return InMemoryCursor(matched)

    async def count_documents(self, query: Optional[Dict[str, Any]] = None) -> int:
        query = query or {}
        return sum(1 for d in self._docs if all(d.get(k) == v for k, v in query.items()))


class InMemoryCursor:
    def __init__(self, docs: List[Dict[str, Any]]) -> None:
        self._docs = docs

    async def to_list(self, length: Optional[int] = None) -> List[Dict[str, Any]]:
        if length is None:
            return list(self._docs)
        return list(self._docs[:length])


class InMemoryDatabase:
    def __init__(self) -> None:
        self._collections: Dict[str, InMemoryCollection] = {}

    def __getitem__(self, name: str) -> InMemoryCollection:
        if name not in self._collections:
            self._collections[name] = InMemoryCollection()
        return self._collections[name]


class Database:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None
    in_memory: Optional[InMemoryDatabase] = None
    connected: bool = False


db = Database()


async def connect() -> None:
    """Connect to MongoDB. On failure, set up the in-memory fallback."""
    try:
        client = AsyncIOMotorClient(settings.mongodb_uri, serverSelectionTimeoutMS=2000)
        await client.admin.command("ping")
        db.client = client
        db.db = client[settings.mongodb_db]
        db.connected = True
        logger.info("Connected to MongoDB at %s", settings.mongodb_uri)
    except (PyMongoError, Exception) as exc:  # pragma: no cover - network-dependent
        logger.warning("MongoDB unavailable (%s); using in-memory store.", exc)
        db.in_memory = InMemoryDatabase()
        db.connected = False


async def disconnect() -> None:
    if db.client is not None:
        db.client.close()
        db.client = None
        db.db = None
    db.in_memory = None
    db.connected = False


def get_collection(name: str):
    """Return the live mongo collection or the in-memory fallback."""
    if db.db is not None:
        return db.db[name]
    if db.in_memory is None:
        db.in_memory = InMemoryDatabase()
    return db.in_memory[name]


def get_mcp_client():
    """Return the shared MongoDB MCP client (Motor fallback when MCP disabled)."""
    from .services.mongodb_mcp import get_mcp_client as _get_mcp_client

    return _get_mcp_client()


# Known collection names — referenced across the app for consistency.
RESUMES_COLLECTION = "resumes"
JOBS_COLLECTION = "jobs"
ANALYSES_COLLECTION = "analyses"
REPORTS_COLLECTION = "reports"
INTERVIEWS_COLLECTION = "interviews"


async def seed_jobs_if_empty() -> int:
    """Insert seeded JDs once. Returns the number inserted (0 if already present)."""
    from .data.jobs_seed import JOBS_SEED

    jobs = get_collection("jobs")
    existing = await jobs.count_documents({})
    if existing:
        return 0
    await jobs.insert_many([dict(j) for j in JOBS_SEED])
    return len(JOBS_SEED)
