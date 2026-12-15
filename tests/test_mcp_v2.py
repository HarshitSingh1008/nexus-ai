import asyncio
import json
from pathlib import Path
import shutil
import sys
import types
import uuid

import pytest

from nexus_tools.mcp_client import MCPClient, MCPManager, _SessionOwner
from nexus_tools import mcp_client


@pytest.fixture
def config_dir():
    directory = Path(__file__).resolve().parent / (".mcp_v2_" + uuid.uuid4().hex)
    directory.mkdir()
    try:
        yield directory
    finally:
        shutil.rmtree(directory, ignore_errors=True)


_STDIO_SERVER = """
import anyio
from mcp.server.mcpserver import MCPServer

server = MCPServer("nexus-test-server")

@server.tool()
def add_numbers(left: int, right: int) -> str:
    \"\"\"Add two integers.\"\"\"
    return str(left + right)

anyio.run(server.run_stdio_async)
"""


def test_official_sdk_stdio_initialize_schema_and_tool_round_trip(config_dir):
    manager = MCPManager(config_dir / "mcp_servers.json")
    try:
        tools = manager.connect_server(
            "integration",
            [sys.executable, "-c", _STDIO_SERVER],
            persist=False,
            register_tools=False,
        )
        assert tools == ["add_numbers"]

        descriptors = manager.list_tool_descriptors()["integration"]
        assert descriptors[0]["inputSchema"]["type"] == "object"
        assert descriptors[0]["inputSchema"]["properties"]["left"]["type"] == "integer"
        assert manager.call_tool("integration", "add_numbers", {"left": 2, "right": 3}) == "5"
        assert manager.health("integration")["integration"]["healthy"] is True
    finally:
        asyncio.run(manager.close_all())


def test_configured_http_server_uses_streamable_http_transport(config_dir, monkeypatch):
    config_path = config_dir / "mcp_servers.json"
    config_path.write_text(
        json.dumps({"mcpServers": {"remote": {"type": "http", "url": "https://example.test/mcp"}}}),
        encoding="utf-8",
    )
    manager = MCPManager(config_path)
    calls = []

    def fake_connect(name, url, persist=True, register_tools=True):
        calls.append((name, url, persist, register_tools))
        return ["remote_tool"]

    monkeypatch.setattr(manager, "connect_http_server", fake_connect)
    assert manager.connect_configured_server("remote", register_tools=False) == ["remote_tool"]
    assert calls == [("remote", "https://example.test/mcp", False, False)]


def test_bridge_http_connect_health_and_disconnect_actions(monkeypatch):
    class FakeManager:
        def __init__(self):
            self.actions = []

        def connect_http_server(self, name, url):
            self.actions.append(("connect", name, url))
            return ["remote_tool"]

        def health(self, name):
            self.actions.append(("health", name))
            return {name: {"connected": True, "healthy": True, "transport": "http"}}

        def disconnect_server(self, name):
            self.actions.append(("disconnect", name))
            return True

    manager = FakeManager()
    monkeypatch.setattr(mcp_client, "get_mcp_manager", lambda: manager)
    from nexus_tools.tools.t27_mcp_bridge import mcp_bridge

    connected = json.loads(
        mcp_bridge(action="connect", server_name="remote", url="https://example.test/mcp")
    )
    health = json.loads(mcp_bridge(action="health", server_name="remote"))
    disconnected = json.loads(mcp_bridge(action="disconnect", server_name="remote"))

    assert connected["success"] is True
    assert connected["result"]["tools"] == ["remote_tool"]
    assert health["result"]["remote"]["healthy"] is True
    assert disconnected["result"]["disconnected"] is True
    assert manager.actions == [
        ("connect", "remote", "https://example.test/mcp"),
        ("health", "remote"),
        ("disconnect", "remote"),
    ]


def test_boot_skips_configured_stdio_when_launcher_is_missing(config_dir, monkeypatch):
    config_path = config_dir / "mcp_servers.json"
    config_path.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "node-server": {"type": "stdio", "command": "npx", "args": ["example-server"]},
                    "python-server": {"type": "stdio", "command": "uvx", "args": ["example-server"]},
                }
            }
        ),
        encoding="utf-8",
    )
    manager = MCPManager(config_path)
    monkeypatch.setattr(manager, "_launcher_available", lambda command: False)

    def unexpected_connect(*args, **kwargs):
        raise AssertionError("A missing configured launcher must not be invoked during boot")

    monkeypatch.setattr(manager, "connect_server", unexpected_connect)
    assert manager.load_configured_servers() == {}


def test_dynamic_registration_attaches_full_input_schema(monkeypatch):
    schema = {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "Search phrase"}},
        "required": ["query"],
    }
    registered = {}

    class FakeRegistry:
        def register(self, function, source):
            registered["function"] = function
            registered["source"] = source

        def set_tool_schema(self, name, input_schema):
            registered["schema"] = (name, input_schema)

    fake_registry_module = types.ModuleType("nexus_tools.registry")
    fake_registry_module.get_tool_registry = lambda: FakeRegistry()
    monkeypatch.setitem(sys.modules, "nexus_tools.registry", fake_registry_module)

    manager = MCPManager()
    owner = object.__new__(_SessionOwner)
    client = MCPClient(
        owner=owner,
        runner=lambda coroutine: None,
        transport_kind="stdio",
    )
    from nexus_tools.mcp_client import MCPToolDescriptor

    registered_names = manager._register_tools(
        "search",
        client,
        [MCPToolDescriptor("query", "Search remotely.", schema)],
    )

    assert registered_names == ["mcp_search_query"]
    assert registered["function"].__name__ == "mcp_search_query"
    assert registered["function"].__doc__ == "Search remotely."
    assert registered["schema"] == ("mcp_search_query", schema)
