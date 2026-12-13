"""
NEXUS AI v4.0 — Model Context Protocol (MCP) Client & Tool Bridge
Inspired by OpenJarvis MCP client/transport primitives.

Supports:
- JSON-RPC 2.0 over stdio subprocesses (`StdioTransport`)
- In-process transport for testing (`InProcessTransport`)
- Dynamic tool discovery (`tools/list`) and invocation (`tools/call`)
- Persistent server registry at APP_ROOT/mcp_servers.json
- Registering discovered MCP tools directly into NEXUS ToolRegistry
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
import itertools
import json
import logging
import os
from pathlib import Path
import queue
import subprocess
import threading
from typing import Any, Callable, Dict, List, Optional

from nexus_config.settings import APP_ROOT

logger = logging.getLogger("nexus.mcp")


class MCPError(RuntimeError):
    def __init__(self, code: int, message: str, data: Any = None) -> None:
        super().__init__(f"MCP error {code}: {message}")
        self.code = code
        self.data = data


class StdioTransport:
    """JSON-RPC 2.0 newline-delimited transport over subprocess stdin/stdout."""

    def __init__(
        self,
        command: List[str],
        env: Optional[Dict[str, str]] = None,
        timeout: float = 60.0,
    ) -> None:
        self._command = command
        self._env = env
        self._timeout = timeout
        self._proc: Optional[subprocess.Popen[str]] = None
        self._queue: queue.Queue[Any] = queue.Queue(maxsize=512)
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._start()

    def _start(self) -> None:
        merged_env = os.environ.copy()
        if self._env:
            merged_env.update(self._env)
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        self._proc = subprocess.Popen(
            self._command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=merged_env,
            creationflags=creationflags,
        )
        threading.Thread(target=self._read_loop, daemon=True, name="nexus-mcp-stdout").start()

    def _read_loop(self) -> None:
        assert self._proc and self._proc.stdout
        try:
            for line in self._proc.stdout:
                if self._stop.is_set():
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                    if "id" in msg:
                        self._queue.put(msg)
                except json.JSONDecodeError:
                    continue
        except Exception:
            pass

    def send(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            if not self._proc or not self._proc.stdin or self._proc.poll() is not None:
                raise RuntimeError("MCP server process is not running")
            self._proc.stdin.write(json.dumps(payload) + "\n")
            self._proc.stdin.flush()
            req_id = payload.get("id")
            while True:
                msg = self._queue.get(timeout=self._timeout)
                if msg.get("id") == req_id:
                    return msg

    def send_notification(self, payload: Dict[str, Any]) -> None:
        with self._lock:
            if self._proc and self._proc.stdin and self._proc.poll() is None:
                self._proc.stdin.write(json.dumps(payload) + "\n")
                self._proc.stdin.flush()

    def close(self) -> None:
        self._stop.set()
        if self._proc and self._proc.poll() is None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=2.0)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass


@dataclass
class MCPToolDescriptor:
    name: str
    description: str
    input_schema: Dict[str, Any] = field(default_factory=dict)


class MCPClient:
    """Minimal MCP client implementing initialize, tools/list, and tools/call."""

    def __init__(self, transport: Any) -> None:
        self._transport = transport
        self._id_gen = itertools.count(1)
        self._lock = threading.RLock()
        self._initialized = False

    def _call(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        with self._lock:
            req = {
                "jsonrpc": "2.0",
                "id": next(self._id_gen),
                "method": method,
                "params": params or {},
            }
            resp = self._transport.send(req)
        if resp.get("error"):
            err = resp["error"]
            raise MCPError(err.get("code", -1), err.get("message", "Unknown MCP error"), err.get("data"))
        return resp.get("result") or {}

    def initialize(self) -> Dict[str, Any]:
        res = self._call(
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "nexus-ai", "version": "4.0.0"},
            },
        )
        self._transport.send_notification(
            {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}
        )
        self._initialized = True
        return res

    def list_tools(self) -> List[MCPToolDescriptor]:
        res = self._call("tools/list")
        return [
            MCPToolDescriptor(
                name=t["name"],
                description=t.get("description", ""),
                input_schema=t.get("inputSchema", {}),
            )
            for t in res.get("tools", [])
        ]

    def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> str:
        res = self._call("tools/call", {"name": name, "arguments": arguments or {}})
        content = res.get("content", [])
        if isinstance(content, list):
            parts = []
            for item in content:
                if isinstance(item, dict) and item.get("type") == "text":
                    parts.append(str(item.get("text", "")))
                else:
                    parts.append(json.dumps(item))
            return "\n".join(parts)
        return json.dumps(res)

    def close(self) -> None:
        self._transport.close()


class MCPManager:
    """Manages connected MCP servers and registers their tools into ToolRegistry."""

    def __init__(self, config_path: Optional[Path] = None) -> None:
        self._config_path = config_path or (APP_ROOT / "mcp_servers.json")
        self._clients: Dict[str, MCPClient] = {}
        self._lock = threading.Lock()

    def connect_server(
        self,
        name: str,
        command: List[str],
        env: Optional[Dict[str, str]] = None,
        persist: bool = True,
        register_tools: bool = True,
    ) -> List[str]:
        transport = StdioTransport(command=command, env=env)
        client = MCPClient(transport)
        client.initialize()
        tools = client.list_tools()

        with self._lock:
            old = self._clients.pop(name, None)
            if old:
                old.close()
            self._clients[name] = client

        if persist:
            self._save_server_config(name, command, env)

        registered: List[str] = []
        if register_tools:
            from nexus_tools.registry import get_tool_registry

            reg = get_tool_registry()
            for desc in tools:
                tool_id = f"mcp_{name}_{desc.name}"

                def _make_fn(c: MCPClient, remote_name: str, t_desc: str, tid: str) -> Callable[..., str]:
                    def _fn(**kwargs: Any) -> str:
                        try:
                            out = c.call_tool(remote_name, kwargs)
                            return json.dumps({"success": True, "result": out, "error": None})
                        except Exception as exc:
                            return json.dumps({"success": False, "result": None, "error": str(exc)})

                    _fn.__name__ = tid
                    _fn.__doc__ = t_desc or f"MCP tool {remote_name} from {name}"
                    return _fn

                reg.register(_make_fn(client, desc.name, desc.description, tool_id), name=tool_id, source="plugin")
                registered.append(tool_id)
        else:
            registered = [t.name for t in tools]
        return registered

    def list_servers(self) -> Dict[str, List[str]]:
        with self._lock:
            items = list(self._clients.items())
        out: Dict[str, List[str]] = {}
        for name, client in items:
            try:
                out[name] = [t.name for t in client.list_tools()]
            except Exception:
                out[name] = []
        return out

    def call_tool(self, server_name: str, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> str:
        with self._lock:
            client = self._clients.get(server_name)
        if not client:
            raise KeyError(f"MCP server '{server_name}' is not connected")
        return client.call_tool(tool_name, arguments)

    def load_configured_servers(self) -> Dict[str, List[str]]:
        if not self._config_path.exists():
            return {}
        try:
            cfg = json.loads(self._config_path.read_text(encoding="utf-8"))
        except Exception as e:
            logger.warning("Failed to read MCP config %s: %s", self._config_path, e)
            return {}

        servers = cfg.get("mcpServers", cfg) if isinstance(cfg, dict) else {}
        loaded: Dict[str, List[str]] = {}
        for name, spec in servers.items():
            if not isinstance(spec, dict) or spec.get("disabled"):
                continue
            cmd = spec.get("command")
            args = spec.get("args", [])
            if isinstance(cmd, str):
                full_cmd = [cmd] + [str(a) for a in args]
            elif isinstance(cmd, list):
                full_cmd = [str(c) for c in cmd]
            else:
                continue
            try:
                loaded[name] = self.connect_server(
                    name, full_cmd, env=spec.get("env"), persist=False
                )
                logger.info("Connected MCP server '%s' (%d tools)", name, len(loaded[name]))
            except Exception as e:
                logger.warning("Failed to connect MCP server '%s': %s", name, e)
        return loaded

    def close_all(self) -> None:
        with self._lock:
            clients = list(self._clients.values())
            self._clients.clear()
        for c in clients:
            try:
                c.close()
            except Exception:
                pass

    def _save_server_config(
        self, name: str, command: List[str], env: Optional[Dict[str, str]]
    ) -> None:
        try:
            self._config_path.parent.mkdir(parents=True, exist_ok=True)
            data: Dict[str, Any] = {"mcpServers": {}}
            if self._config_path.exists():
                loaded = json.loads(self._config_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    data = loaded
            servers = data.setdefault("mcpServers", {})
            servers[name] = {
                "command": command[0],
                "args": command[1:],
                **({"env": env} if env else {}),
            }
            self._config_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning("Failed to save MCP config: %s", e)


@lru_cache(maxsize=1)
def get_mcp_manager() -> MCPManager:
    return MCPManager()
