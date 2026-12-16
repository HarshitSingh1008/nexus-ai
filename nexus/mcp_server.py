"""NEXUS stdio MCP server exposing canonical desktop capabilities."""

from __future__ import annotations

from typing import Any, Dict


def create_server():
    try:
        from mcp.server.fastmcp import FastMCP
    except Exception as exc:
        raise RuntimeError("Official mcp SDK is required (mcp>=2.3.0)") from exc

    server = FastMCP("NEXUS")
    from nexus_tools.registry import get_tool_registry
    registry = get_tool_registry()
    registry.load_builtin_tools()

    async def execute(name: str, payload: Dict[str, Any]) -> str:
        return await registry.execute(name, payload, is_ui=False)

    @server.tool()
    async def screen_probe(action: str = "see", **kwargs: Any) -> str:
        return await execute("screen_probe", {"action": action, **kwargs})

    @server.tool()
    async def desktop_automation(action: str, **kwargs: Any) -> str:
        return await execute("desktop_automation", {"action": action, **kwargs})

    @server.tool()
    async def task_runner(action: str, **kwargs: Any) -> str:
        return await execute("task_runner", {"action": action, **kwargs})

    @server.tool()
    async def knowledge_memory(action: str, **kwargs: Any) -> str:
        return await execute("knowledge_memory", {"action": action, **kwargs})

    @server.tool()
    async def file_manager(operation: str, path: str = "", **kwargs: Any) -> str:
        payload = {"operation": operation, "path": path, **kwargs}
        return await execute("file_manager", payload)

    return server


def main() -> None:
    create_server().run(transport="stdio")


if __name__ == "__main__":
    main()
