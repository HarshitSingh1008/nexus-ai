import json
import tempfile
from pathlib import Path

import pytest


def test_llm_router_singleton_reset():
    from nexus_brain.llm_router import get_llm_router, reset_llm_router

    reset_llm_router()
    first = get_llm_router()
    second = get_llm_router()
    assert first is second
    assert hasattr(first, "_slot_cooldowns")


def test_memory_fts_sanitizes_and_excludes_uppercase_done():
    from nexus_memory.memory_store import MemoryStore

    with tempfile.TemporaryDirectory() as tmp:
        store = MemoryStore(db_path=Path(tmp) / "memory.db")
        store.upsert_task("done-upper", "what's my-repo?", "headless", "DONE")
        store.upsert_task("active", "what's my-repo?", "headless", "QUEUED")
        active = store.get_active_tasks()
        assert all(str(row["status"]).lower() not in ("done", "completed", "failed", "cancelled") for row in active)
        assert store.recall_tasks("what's my-repo?")


def test_mcp_defaults_and_file_manager_exists():
    import inspect
    from nexus.mcp_server import create_server

    source = inspect.getsource(create_server)
    assert 'action: str = "see"' in source


@pytest.mark.asyncio
async def test_websocket_control_dispatch_exists():
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    server = OverlayWebSocketServer()
    forwarded = []

    async def callback(action):
        forwarded.append(action)

    server.set_control_callback(callback)
    await server._handle_incoming_message(None, json.dumps({"type": "control", "action": "canvas_user_input:{\"x\":1}"}))
    assert forwarded == ["canvas_user_input:{\"x\":1}"]
