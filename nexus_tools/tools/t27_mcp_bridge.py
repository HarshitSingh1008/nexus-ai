"""NEXUS AI tool for connecting to and using external MCP servers."""

import json
from typing import Any, Dict, List, Optional


def mcp_bridge(
    action: str,
    server_name: str = "",
    server: str = "",
    command: Optional[List[str]] = None,
    tool_name: str = "",
    tool: str = "",
    tool_args: Optional[Dict[str, Any]] = None,
    arguments: Optional[Dict[str, Any]] = None,
    url: str = "",
    transport: str = "",
    env: Optional[Dict[str, str]] = None,
    spec: Optional[Dict[str, Any]] = None,
    approved: bool = False,
) -> str:
    """Lazy-loaded multi-transport MCP hub: list_catalog, list_tools, call_tool, register_server, disconnect, disconnect_all.

    Returns:
        JSON string with keys: success, result, error.
    """
    try:
        from nexus_tools import mcp_client as _mc
        from nexus_tools.mcp_hub import get_mcp_hub

        act = (action or "").strip().lower()
        # Preserve legacy mcp_client hook when monkeypatched in unit tests
        if getattr(_mc.get_mcp_manager, "__module__", "") != "nexus_tools.mcp_client":
            manager = _mc.get_mcp_manager()
            if act == "list":
                return _response(True, {"servers": manager.list_servers(), "tools": manager.list_tool_descriptors()}, None)
            if act == "connect":
                tools = (
                    manager.connect_server(server_name, command, env=env)
                    if command
                    else (manager.connect_http_server(server_name, url) if (url or transport.lower() in ("http", "streamable-http", "streamable_http")) else manager.connect_configured_server(server_name))
                )
                return _response(True, {"server": server_name, "tools": tools}, None)
            if act == "disconnect":
                return _response(True, {"server": server_name, "disconnected": manager.disconnect_server(server_name)}, None)
            if act == "health":
                return _response(True, manager.health(server_name or None), None)
            if act == "call":
                return _response(True, manager.call_tool(server_name, tool_name, tool_args or {}), None)

        hub = get_mcp_hub()
        srv = (server or server_name or "").strip()
        tl = (tool or tool_name or "").strip()
        args = arguments if arguments is not None else (tool_args or {})

        if act in ("list_catalog", "list"):
            result = hub.list_catalog()
        elif act in ("list_tools", "connect"):
            if not srv:
                return _response(False, None, "server is required")
            if command or url:
                hub.register_server(
                    srv,
                    {
                        "transport": transport or ("http" if url else "stdio"),
                        "command": command[0] if command else "",
                        "args": list(command[1:]) if command and len(command) > 1 else [],
                        "url": url,
                        "env": env or {},
                    },
                )
            result = hub.list_tools(srv)
        elif act == "register_server":
            if not srv:
                return _response(False, None, "server is required")
            reg_spec = dict(spec or {})
            if not reg_spec:
                reg_spec = {
                    "transport": transport or ("http" if url else "stdio"),
                    "command": command[0] if command else "",
                    "args": list(command[1:]) if command and len(command) > 1 else [],
                    "url": url,
                    "env": env or {},
                }
            result = hub.register_server(srv, reg_spec)
        elif act in ("call_tool", "call"):
            if not srv or not tl:
                return _response(False, None, "server and tool are required")
            res = hub.call_tool(srv, tl, args, approved=approved)
            if not res.get("success"):
                return json.dumps({"success": False, "result": res, "error": res.get("error")}, ensure_ascii=False)
            result = res
        elif act == "disconnect":
            if not srv:
                return _response(False, None, "server is required")
            result = {"server": srv, "disconnected": hub.disconnect(srv)}
        elif act == "disconnect_all":
            result = {"disconnected_count": hub.disconnect_all()}
        elif act == "health":
            result = hub.list_catalog()
        else:
            return _response(
                False,
                None,
                f"Unknown action '{action}'. Use list_catalog, list_tools, call_tool, register_server, disconnect, or disconnect_all.",
            )
        return _response(True, result, None)
    except PermissionError as exc:
        return json.dumps({"success": False, "needs_auth": True, "result": None, "error": str(exc)}, ensure_ascii=False)
    except (FileNotFoundError, KeyError, ValueError) as exc:
        return _response(False, None, str(exc))
    except Exception as exc:
        return _response(False, None, f"MCP operation failed ({type(exc).__name__}: {exc})")


def _response(success: bool, result: Any, error: Optional[str]) -> str:
    return json.dumps(
        {"success": success, "result": result, "error": error},
        ensure_ascii=False,
    )
