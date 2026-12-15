"""NEXUS AI tool for connecting to and using external MCP servers."""

import json
from typing import Any, Dict, List, Optional


def mcp_bridge(
    action: str,
    server_name: str = "",
    command: Optional[List[str]] = None,
    tool_name: str = "",
    tool_args: Optional[Dict[str, Any]] = None,
    url: str = "",
    transport: str = "",
    env: Optional[Dict[str, str]] = None,
) -> str:
    """Connect to, inspect, call, disconnect, or health-check an MCP server.

    Args:
        action: "connect", "disconnect", "list", "call", or "health".
        server_name: Logical name of a configured or connected MCP server.
        command: Command and arguments for a stdio server.
        tool_name: Remote tool name for a "call" action.
        tool_args: Arguments passed to the remote tool.
        url: Streamable HTTP endpoint for an HTTP server.
        transport: Optional transport name ("stdio" or "http").
        env: Optional environment overrides for a stdio server.

    Returns:
        JSON string with keys: success, result, error.
    """
    try:
        from nexus_tools.mcp_client import get_mcp_manager

        manager = get_mcp_manager()
        action = (action or "").strip().lower()

        if action == "list":
            result = {
                "servers": manager.list_servers(),
                "tools": manager.list_tool_descriptors(),
            }
        elif action == "connect":
            if not server_name:
                return _response(False, None, "server_name is required")
            if command:
                tools = manager.connect_server(server_name, command, env=env)
            elif url or transport.lower() in ("http", "streamable-http", "streamable_http"):
                tools = manager.connect_http_server(server_name, url)
            else:
                tools = manager.connect_configured_server(server_name)
            result = {"server": server_name, "tools": tools}
        elif action == "disconnect":
            if not server_name:
                return _response(False, None, "server_name is required")
            result = {"server": server_name, "disconnected": manager.disconnect_server(server_name)}
        elif action == "health":
            result = manager.health(server_name or None)
        elif action == "call":
            if not server_name or not tool_name:
                return _response(False, None, "server_name and tool_name are required")
            result = manager.call_tool(server_name, tool_name, tool_args or {})
        else:
            return _response(
                False,
                None,
                f"Unknown action '{action}'. Use connect, disconnect, list, call, or health.",
            )
        return _response(True, result, None)
    except (FileNotFoundError, KeyError, ValueError) as exc:
        return _response(False, None, str(exc))
    except Exception as exc:
        # SDK/transport errors can include credentials embedded in endpoint URLs.
        return _response(False, None, f"MCP operation failed ({type(exc).__name__})")


def _response(success: bool, result: Any, error: Optional[str]) -> str:
    return json.dumps(
        {"success": success, "result": result, "error": error},
        ensure_ascii=False,
    )
