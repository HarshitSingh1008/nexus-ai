"""Tests for OpenJarvis best-of-both-worlds omni-agent capabilities."""

import asyncio
import json
import sqlite3
from unittest.mock import AsyncMock, MagicMock

import pytest


def test_loop_guard_identical_and_pingpong():
    from nexus_brain.loop_guard import LoopGuard, LoopGuardConfig

    guard = LoopGuard(LoopGuardConfig(max_identical_calls=2, warn_before_block=True))
    assert guard.check_call("web_search", '{"q":"a"}').blocked is False
    assert guard.check_call("web_search", '{"q":"a"}').blocked is False
    # 3rd identical call triggers warning first
    v3 = guard.check_call("web_search", '{"q":"a"}')
    assert v3.warned is True and v3.blocked is False
    # 4th identical call blocks
    v4 = guard.check_call("web_search", '{"q":"a"}')
    assert v4.blocked is True

    # Ping-pong A-B-A-B detection
    g2 = LoopGuard(LoopGuardConfig(max_identical_calls=10, warn_before_block=False))
    assert g2.check_call("tool_a", "1").blocked is False
    assert g2.check_call("tool_b", "2").blocked is False
    assert g2.check_call("tool_a", "3").blocked is False
    assert g2.check_call("tool_b", "4").blocked is True


def test_local_react_loop_executes_tools_without_groq_key(monkeypatch):
    from nexus_brain.llm_router import LLMResponse
    from nexus_brain.orchestrator import AgentOrchestrator
    from nexus_brain.agent_state import make_initial_state
    from nexus_brain.timing import get_tracer

    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    orch = AgentOrchestrator()
    # Force local ReAct path
    orch._agent_executor = None
    orch._tts_engine = None

    mock_router = MagicMock()
    mock_router.generate = AsyncMock(
        side_effect=[
            LLMResponse(
                content='{"tool": "db_query", "args": {"query": "SELECT 2 + 2 AS ans"}}',
                provider="ollama",
                model="test",
                success=True,
            ),
            LLMResponse(
                content='{"final": "The answer is 4."}',
                provider="ollama",
                model="test",
                success=True,
            ),
        ]
    )
    orch._llm_router = mock_router

    state = make_initial_state("What is 2+2?", session_id="s1")
    tracer = get_tracer()
    tracer.start_request("text", "What is 2+2?")
    res = asyncio.run(orch._run_planner_path(state, "req-1", tracer, "What is 2+2?"))
    assert res["final_response"] == "The answer is 4."
    assert res["llm_calls"] == 2


def test_mcp_client_initialize_list_and_call():
    from nexus_tools.mcp_client import MCPClient

    class FakeTransport:
        def __init__(self):
            self.notified = []

        def send(self, req):
            m = req["method"]
            if m == "initialize":
                return {"jsonrpc": "2.0", "id": req["id"], "result": {"capabilities": {}}}
            if m == "tools/list":
                return {
                    "jsonrpc": "2.0",
                    "id": req["id"],
                    "result": {
                        "tools": [{"name": "ping", "description": "Pong tool", "inputSchema": {}}]
                    },
                }
            if m == "tools/call":
                return {
                    "jsonrpc": "2.0",
                    "id": req["id"],
                    "result": {"content": [{"type": "text", "text": "pong!"}]},
                }
            return {"jsonrpc": "2.0", "id": req["id"], "result": {}}

        def send_notification(self, req):
            self.notified.append(req["method"])

        def close(self):
            pass

    t = FakeTransport()
    client = MCPClient(t)
    client.initialize()
    assert "notifications/initialized" in t.notified
    tools = client.list_tools()
    assert [x.name for x in tools] == ["ping"]
    assert client.call_tool("ping", {}) == "pong!"


def test_http_request_blocks_ssrf_and_apply_patch_and_db_query(tmp_path):
    from nexus_tools.tools.t28_http_request import http_request
    from nexus_tools.tools.t29_apply_patch import apply_patch
    from nexus_tools.tools.t30_db_query import db_query

    blocked = json.loads(http_request("http://127.0.0.1:8080/secret"))
    assert blocked["success"] is False
    assert "localhost" in blocked["error"].lower() or "blocked" in blocked["error"].lower()

    meta_blocked = json.loads(http_request("http://169.254.169.254/latest/meta-data/"))
    assert meta_blocked["success"] is False

    target = tmp_path / "sample.txt"
    target.write_text("alpha\nbeta\ngamma\n", encoding="utf-8")
    patch = "--- a/sample.txt\n+++ b/sample.txt\n@@ -1,3 +1,3 @@\n alpha\n-beta\n+BETA_UPDATED\n gamma\n"
    res = json.loads(apply_patch(patch, base_dir=str(tmp_path)))
    assert res["success"] is True
    assert "BETA_UPDATED" in target.read_text(encoding="utf-8")

    db_file = tmp_path / "test.db"
    conn = sqlite3.connect(str(db_file))
    conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
    conn.execute("INSERT INTO items (name) VALUES ('nexus')")
    conn.commit()
    conn.close()

    q_ok = json.loads(db_query("SELECT name FROM items", db_path=str(db_file)))
    assert q_ok["success"] is True
    assert q_ok["result"]["rows"] == [{"name": "nexus"}]

    q_block = json.loads(db_query("DROP TABLE items", db_path=str(db_file), read_only=True))
    assert q_block["success"] is False


def test_skill_catalog_and_tool_registration(tmp_path, monkeypatch):
    from nexus_brain.skill_catalog import SkillCatalog
    import nexus_brain.skill_catalog as cat_mod
    from nexus_tools.tools.t31_skill_loader import skill_manager
    from nexus_tools.registry import ToolRegistry

    cat = SkillCatalog(skills_dir=tmp_path / "skills")
    monkeypatch.setattr(cat_mod, "get_skill_catalog", lambda: cat)

    listed = json.loads(skill_manager("list"))
    assert listed["success"] is True
    names = {s["name"] for s in listed["result"]}
    assert {"deep-research", "code-review", "system-audit", "morning-digest", "data-analysis"} <= names

    saved = json.loads(
        skill_manager(
            "save",
            name="custom-deploy",
            description="Deploy helper",
            instructions="Run tests then package",
            tags=["deploy"],
        )
    )
    assert saved["success"] is True
    assert cat.get("custom-deploy") is not None

    reg = ToolRegistry()
    reg.load_builtin_tools()
    for tool_name in ("scheduler", "mcp_bridge", "http_request", "apply_patch", "db_query", "skill_manager"):
        assert tool_name in reg.list_tools()
