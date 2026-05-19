"""MongoDB Atlas MCP Server integration.

When ``USE_MONGODB_MCP=true`` is set, ``MongoDBMCPClient`` launches the official
``@mongodb-js/mongodb-mcp-server`` Node package as a subprocess and speaks the
Model Context Protocol (JSON-RPC 2.0 over stdio) to it. Otherwise it transparently
wraps the existing Motor / in-memory client so the rest of the codebase, tests,
and CI work unchanged without Node.js installed.

The MCP wire protocol implemented here follows the spec:
    {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
     "params": {"name": "find", "arguments": {...}}}
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import uuid
from typing import Any, Dict, List, Optional

from ..config import settings
from ..database import get_collection

logger = logging.getLogger(__name__)


def _mcp_enabled() -> bool:
    return os.getenv("USE_MONGODB_MCP", "false").strip().lower() in {"1", "true", "yes"}


class MongoDBMCPClient:
    """Lightweight client for the MongoDB Atlas MCP server.

    Methods (``find``, ``insert_one``, ``update_one``, ``aggregate``) are async and
    will:
      * Speak MCP / JSON-RPC 2.0 to ``npx @mongodb-js/mongodb-mcp-server`` over
        stdio when ``USE_MONGODB_MCP=true`` and a Node subprocess is reachable.
      * Otherwise call the existing Motor / in-memory collection so the rest of
        the application behaves identically.

    The class is safe to instantiate without Node.js installed; the subprocess is
    only started lazily on the first MCP call.
    """

    def __init__(self, connection_string: Optional[str] = None) -> None:
        self.connection_string = connection_string or os.getenv(
            "MDB_MCP_CONNECTION_STRING", settings.mongodb_uri
        )
        self.use_mcp = _mcp_enabled()
        self._proc: Optional[asyncio.subprocess.Process] = None
        self._next_id = 1
        self._lock = asyncio.Lock()
        self._initialized = False

    # ---------------------------------------------------------------- helpers

    def _make_request(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Build a JSON-RPC 2.0 request envelope (the MCP wire format)."""
        req: Dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": self._next_id,
            "method": method,
        }
        if params is not None:
            req["params"] = params
        self._next_id += 1
        return req

    def _make_tool_call(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Build an MCP ``tools/call`` request for a named tool."""
        return self._make_request(
            "tools/call", {"name": tool_name, "arguments": arguments}
        )

    async def _ensure_proc(self) -> Optional[asyncio.subprocess.Process]:
        if not self.use_mcp:
            return None
        if self._proc is not None and self._proc.returncode is None:
            return self._proc
        try:  # pragma: no cover - requires Node.js
            self._proc = await asyncio.create_subprocess_exec(
                "npx",
                "-y",
                "@mongodb-js/mongodb-mcp-server",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "MDB_MCP_CONNECTION_STRING": self.connection_string},
            )
            await self._send(
                self._make_request(
                    "initialize",
                    {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {
                            "name": "karyanvesh-career-agent",
                            "version": "1.0.0",
                        },
                    },
                )
            )
            self._initialized = True
            return self._proc
        except FileNotFoundError:
            logger.warning("npx not found; falling back to Motor client.")
            self.use_mcp = False
            return None
        except Exception as exc:  # pragma: no cover
            logger.warning("MongoDB MCP server failed to start (%s); using fallback.", exc)
            self.use_mcp = False
            return None

    async def _send(self, request: Dict[str, Any]) -> Dict[str, Any]:  # pragma: no cover
        """Write a JSON-RPC request and read one JSON response line."""
        proc = self._proc
        assert proc is not None and proc.stdin is not None and proc.stdout is not None
        async with self._lock:
            proc.stdin.write((json.dumps(request) + "\n").encode("utf-8"))
            await proc.stdin.drain()
            line = await proc.stdout.readline()
            if not line:
                raise RuntimeError("MCP server closed the connection")
            return json.loads(line.decode("utf-8"))

    async def _call_tool(
        self, tool_name: str, arguments: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        proc = await self._ensure_proc()
        if proc is None:
            return None
        try:  # pragma: no cover - requires Node.js
            return await self._send(self._make_tool_call(tool_name, arguments))
        except Exception as exc:  # pragma: no cover
            logger.warning("MCP tools/call failed (%s); falling back to Motor.", exc)
            self.use_mcp = False
            return None

    # ------------------------------------------------------------------- API

    async def find(
        self,
        collection: str,
        query: Optional[Dict[str, Any]] = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        query = query or {}
        if self.use_mcp:
            resp = await self._call_tool(
                "find",
                {"collection": collection, "filter": query, "limit": limit},
            )
            if resp is not None:  # pragma: no cover
                return _extract_documents(resp)
        coll = get_collection(collection)
        cursor = coll.find(query)
        return await cursor.to_list(length=limit)

    async def insert_one(self, collection: str, document: Dict[str, Any]) -> str:
        document = dict(document)
        if "_id" not in document and "session_id" not in document:
            document["_id"] = str(uuid.uuid4())
        if self.use_mcp:
            resp = await self._call_tool(
                "insert-one",
                {"collection": collection, "document": document},
            )
            if resp is not None:  # pragma: no cover
                doc_id = _extract_inserted_id(resp)
                if doc_id is not None:
                    return doc_id
        coll = get_collection(collection)
        result = await coll.insert_one(document)
        inserted = getattr(result, "inserted_id", None)
        return str(inserted) if inserted is not None else str(
            document.get("_id") or document.get("session_id")
        )

    async def update_one(
        self,
        collection: str,
        filter_: Dict[str, Any],
        update: Dict[str, Any],
        upsert: bool = False,
    ) -> Dict[str, Any]:
        if self.use_mcp:
            resp = await self._call_tool(
                "update-one",
                {
                    "collection": collection,
                    "filter": filter_,
                    "update": update,
                    "upsert": upsert,
                },
            )
            if resp is not None:  # pragma: no cover
                return _extract_update_summary(resp)
        coll = get_collection(collection)
        result = await coll.update_one(filter_, update, upsert=upsert)
        return {
            "matched": getattr(result, "matched_count", 0),
            "modified": getattr(result, "modified_count", 0),
        }

    async def aggregate(
        self, collection: str, pipeline: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        if self.use_mcp:
            resp = await self._call_tool(
                "aggregate",
                {"collection": collection, "pipeline": pipeline},
            )
            if resp is not None:  # pragma: no cover
                return _extract_documents(resp)
        coll = get_collection(collection)
        if hasattr(coll, "aggregate"):
            cursor = coll.aggregate(pipeline)
            if hasattr(cursor, "to_list"):
                return await cursor.to_list(length=None)
        return []

    async def close(self) -> None:
        if self._proc is not None and self._proc.returncode is None:  # pragma: no cover
            try:
                self._proc.terminate()
                await self._proc.wait()
            except Exception:
                pass
        self._proc = None
        self._initialized = False


def _extract_documents(resp: Dict[str, Any]) -> List[Dict[str, Any]]:  # pragma: no cover
    """Pull the document list out of an MCP ``tools/call`` response."""
    result = resp.get("result") or {}
    content = result.get("content") or []
    docs: List[Dict[str, Any]] = []
    for block in content:
        if isinstance(block, dict) and block.get("type") == "text":
            try:
                parsed = json.loads(block.get("text", ""))
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, list):
                docs.extend(d for d in parsed if isinstance(d, dict))
            elif isinstance(parsed, dict):
                docs.append(parsed)
    return docs


def _extract_inserted_id(resp: Dict[str, Any]) -> Optional[str]:  # pragma: no cover
    result = resp.get("result") or {}
    content = result.get("content") or []
    for block in content:
        if isinstance(block, dict) and block.get("type") == "text":
            try:
                parsed = json.loads(block.get("text", ""))
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                if "insertedId" in parsed:
                    return str(parsed["insertedId"])
                if "_id" in parsed:
                    return str(parsed["_id"])
    return None


def _extract_update_summary(resp: Dict[str, Any]) -> Dict[str, Any]:  # pragma: no cover
    result = resp.get("result") or {}
    content = result.get("content") or []
    for block in content:
        if isinstance(block, dict) and block.get("type") == "text":
            try:
                parsed = json.loads(block.get("text", ""))
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                return {
                    "matched": parsed.get("matchedCount", 0),
                    "modified": parsed.get("modifiedCount", 0),
                }
    return {"matched": 0, "modified": 0}


_default_client: Optional[MongoDBMCPClient] = None


def get_mcp_client() -> MongoDBMCPClient:
    """Return a process-wide ``MongoDBMCPClient`` instance."""
    global _default_client
    if _default_client is None:
        _default_client = MongoDBMCPClient()
    return _default_client


def reset_mcp_client() -> None:
    """Test helper: drop the cached client so the next call re-reads env vars."""
    global _default_client
    _default_client = None
