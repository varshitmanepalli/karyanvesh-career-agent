"""Tests for the MongoDB Atlas MCP client.

We exercise the public surface (find / insert_one / update_one / aggregate),
the JSON-RPC 2.0 message construction, and the Motor / in-memory fallback
behavior. No real MCP server or Node runtime is required.
"""

from __future__ import annotations

import json

import pytest

from app.services import mongodb_mcp
from app.services.mongodb_mcp import MongoDBMCPClient


# Async tests opt-in individually so sync helpers don't trip pytest-asyncio warnings.


def setup_function(_fn):
    mongodb_mcp.reset_mcp_client()


def test_client_defaults_to_disabled_without_env(monkeypatch):
    monkeypatch.delenv("USE_MONGODB_MCP", raising=False)
    client = MongoDBMCPClient()
    assert client.use_mcp is False


def test_client_respects_use_mongodb_mcp_env(monkeypatch):
    monkeypatch.setenv("USE_MONGODB_MCP", "true")
    client = MongoDBMCPClient()
    assert client.use_mcp is True

    monkeypatch.setenv("USE_MONGODB_MCP", "false")
    client = MongoDBMCPClient()
    assert client.use_mcp is False


def test_make_request_is_valid_json_rpc_2():
    client = MongoDBMCPClient()
    req = client._make_request("initialize", {"protocolVersion": "2024-11-05"})
    assert req["jsonrpc"] == "2.0"
    assert req["method"] == "initialize"
    assert "id" in req and isinstance(req["id"], int)
    assert req["params"] == {"protocolVersion": "2024-11-05"}

    req2 = client._make_request("tools/list")
    assert req2["id"] == req["id"] + 1


def test_make_tool_call_envelope_matches_mcp_spec():
    """`tools/call` is how MCP clients invoke a server tool."""
    client = MongoDBMCPClient()
    req = client._make_tool_call("find", {"collection": "jobs", "filter": {}})
    assert req["jsonrpc"] == "2.0"
    assert req["method"] == "tools/call"
    assert req["params"]["name"] == "find"
    assert req["params"]["arguments"] == {"collection": "jobs", "filter": {}}
    # Must be JSON-serialisable (this is what we'd write to stdin).
    encoded = json.dumps(req)
    assert "tools/call" in encoded


@pytest.mark.asyncio
async def test_insert_then_find_falls_back_to_motor(monkeypatch):
    monkeypatch.setenv("USE_MONGODB_MCP", "false")
    client = MongoDBMCPClient()

    doc_id = await client.insert_one("mcp_test", {"session_id": "x1", "value": 1})
    assert doc_id

    docs = await client.find("mcp_test", {"session_id": "x1"})
    assert any(d.get("value") == 1 for d in docs)


@pytest.mark.asyncio
async def test_insert_auto_assigns_id_when_missing(monkeypatch):
    monkeypatch.setenv("USE_MONGODB_MCP", "false")
    client = MongoDBMCPClient()

    doc = {"value": "no-id-yet"}
    inserted = await client.insert_one("mcp_test_auto", doc)
    assert inserted

    docs = await client.find("mcp_test_auto", {})
    assert any(d.get("value") == "no-id-yet" for d in docs)


@pytest.mark.asyncio
async def test_update_one_modifies_existing_document(monkeypatch):
    monkeypatch.setenv("USE_MONGODB_MCP", "false")
    client = MongoDBMCPClient()

    await client.insert_one(
        "mcp_test_update", {"session_id": "u1", "status": "pending"}
    )
    summary = await client.update_one(
        "mcp_test_update", {"session_id": "u1"}, {"$set": {"status": "done"}}
    )
    assert summary["matched"] >= 1

    docs = await client.find("mcp_test_update", {"session_id": "u1"})
    assert any(d.get("status") == "done" for d in docs)


@pytest.mark.asyncio
async def test_update_one_upsert_inserts_new(monkeypatch):
    monkeypatch.setenv("USE_MONGODB_MCP", "false")
    client = MongoDBMCPClient()

    summary = await client.update_one(
        "mcp_test_upsert",
        {"session_id": "u2"},
        {"$set": {"created": True}},
        upsert=True,
    )
    assert "matched" in summary
    docs = await client.find("mcp_test_upsert", {"session_id": "u2"})
    assert any(d.get("created") is True for d in docs)


@pytest.mark.asyncio
async def test_find_respects_limit(monkeypatch):
    monkeypatch.setenv("USE_MONGODB_MCP", "false")
    client = MongoDBMCPClient()

    for i in range(5):
        await client.insert_one("mcp_test_limit", {"i": i, "kind": "limit"})

    docs = await client.find("mcp_test_limit", {"kind": "limit"}, limit=2)
    assert len(docs) <= 2


@pytest.mark.asyncio
async def test_aggregate_returns_empty_list_on_inmemory(monkeypatch):
    monkeypatch.setenv("USE_MONGODB_MCP", "false")
    client = MongoDBMCPClient()
    out = await client.aggregate("mcp_test_agg", [{"$match": {}}])
    assert out == []


def test_get_mcp_client_singleton_and_reset(monkeypatch):
    monkeypatch.setenv("USE_MONGODB_MCP", "false")
    a = mongodb_mcp.get_mcp_client()
    b = mongodb_mcp.get_mcp_client()
    assert a is b
    mongodb_mcp.reset_mcp_client()
    c = mongodb_mcp.get_mcp_client()
    assert c is not a


def test_database_module_exposes_get_mcp_client(monkeypatch):
    from app import database

    monkeypatch.setenv("USE_MONGODB_MCP", "false")
    mongodb_mcp.reset_mcp_client()
    client = database.get_mcp_client()
    assert isinstance(client, MongoDBMCPClient)


def test_response_doc_extractor_parses_mcp_text_blocks():
    """``_extract_documents`` should pull JSON out of MCP text content blocks."""
    resp = {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "content": [
                {"type": "text", "text": json.dumps([{"a": 1}, {"a": 2}])}
            ]
        },
    }
    docs = mongodb_mcp._extract_documents(resp)
    assert docs == [{"a": 1}, {"a": 2}]


def test_response_inserted_id_extractor():
    resp = {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "content": [
                {"type": "text", "text": json.dumps({"insertedId": "abc123"})}
            ]
        },
    }
    assert mongodb_mcp._extract_inserted_id(resp) == "abc123"


def test_response_update_summary_extractor():
    resp = {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps({"matchedCount": 1, "modifiedCount": 1}),
                }
            ]
        },
    }
    assert mongodb_mcp._extract_update_summary(resp) == {"matched": 1, "modified": 1}
