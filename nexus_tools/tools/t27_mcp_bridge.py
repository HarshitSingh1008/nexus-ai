"""
NEXUS AI v4.0 — Tool 27: MCP Server Bridge
Connect to external Model Context Protocol (MCP) servers and invoke their tools.
"""

import json
from typing import Any, Dict, List, Optional


def mcp_bridge(
    action: str,
    server_name: str = "",
    command: Optional[List[str]] = None,
    tool_name: str = "",
    tool_args: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Connect to external MCP servers, list discovered tools, or call an MCP tool.

    Args:
        action: "connect", "list", or "call".
        server_name: Logical MCP server name (e.g. "filesystem", "github").
        command: Command list to start stdio MCP server (for "connect").
        tool_name: Remote tool name on the MCP server (for "call").
        tool_args: Dictionary of arguments for the remote tool (for "call").

    Returns:
        JSON string with keys: success, result, error.
    """
    try:
        from nexus_tools.mcp_client import get_mcp_manager

        mgr = get_mcp_manager()
        act = (action or "").strip().lower()

        if act == "list":
            return json.dumps({"success": True, "result": mgr.list_servers(), "error": None})

        if act == "connect":
            if not server_name or not command:
                return json.dumps({
                    "success": False,
                    "result": None,
                    "error": "server_name and command list are required",
                })
            tools = mgr.connect_server(server_name, command)
            return json.dumps({"success": True, "result": {"server": server_name, "tools": tools}, "error": None})

        if act == "call":
            if not server_name or not tool_name:
                return json.dumps({
                    "success": False,
                    "result": None,
                    "error": "server_name and tool_name are required",
                })
            out = mgr.call_tool(server_name, tool_name, tool_args or {})
            return json.dumps({"success": True, "result": out, "error": None})

        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Unknown action '{action}'. Use connect, list, or call.",
        })
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
