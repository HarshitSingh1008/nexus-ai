"""Lazy-Loaded Multi-Transport (Stdio + Streamable HTTP) MCP Hub with Idle Eviction & Security Guard."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

import psutil

from nexus_tools.mcp_catalog import (
    list_catalog_statuses,
    load_catalog,
    resolve_command_path,
    resolve_env_placeholders,
)

_DESTRUCTIVE_MCP_RE = re.compile(
    r"^(delete|drop|remove|force_push|destroy|truncate|write_file|exec|shell|run_command|eval|kill)(_|$)",
    re.I,
)
_SAFE_MCP_ENV_ALLOWLIST = (
    "PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT",
    "TEMP", "TMP", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
    "HOMEDRIVE", "HOMEPATH", "PROGRAMFILES", "PROGRAMFILES(X86)",
    "NODE_PATH", "UV_CACHE_DIR", "HOME", "LANG",
)


def build_safe_mcp_env(server_env: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Build an isolated subprocess environment without inheriting host API secrets."""
    safe_env = {k: os.environ[k] for k in _SAFE_MCP_ENV_ALLOWLIST if k in os.environ}
    if server_env:
        safe_env.update({str(k): str(v) for k, v in server_env.items()})
    return safe_env


def _sanitize_mcp_value(val: Any, source: str) -> Any:
    """Recursively sanitize untrusted strings returned by MCP servers."""
    from nexus_tools.security_guard import sanitize_untrusted_content

    if isinstance(val, str):
        return sanitize_untrusted_content(val, source=source)
    if isinstance(val, list):
        return [_sanitize_mcp_value(x, source) for x in val]
    if isinstance(val, dict):
        return {k: _sanitize_mcp_value(v, source) for k, v in val.items()}
    return val


def _kill_proc_tree(pid: int) -> None:
    try:
        proc = psutil.Process(pid)
        for ch in proc.children(recursive=True):
            try:
                ch.kill()
            except psutil.Error:
                pass
        proc.kill()
        proc.wait(timeout=3)
    except psutil.Error:
        pass


class _StdioMcpConn:
    """Newline-delimited JSON-RPC 2.0 stdio MCP client (lazy-spawned, CREATE_NO_WINDOW)."""

    def __init__(self, name: str, command: str, args: List[str], env: Optional[Dict[str, str]] = None, timeout_s: float = 20.0) -> None:
        self.name = name
        self.timeout_s = timeout_s
        self._lock = threading.Lock()
        self._next_id = 1
        self.last_used = time.monotonic()
        merged_env = build_safe_mcp_env(env)
        kwargs: Dict[str, Any] = {
            "stdin": subprocess.PIPE,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "bufsize": 1,
            "env": merged_env,
        }
        if sys.platform == "win32":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        self.proc = subprocess.Popen([command, *args], **kwargs)
        self._initialize()

    def _rpc(self, method: str, params: Optional[Dict[str, Any]] = None, notify: bool = False) -> Any:
        with self._lock:
            self.last_used = time.monotonic()
            if self.proc.poll() is not None:
                raise RuntimeError(f"MCP stdio server '{self.name}' exited ({self.proc.returncode})")
            req_id = None if notify else self._next_id
            if not notify:
                self._next_id += 1
            msg: Dict[str, Any] = {"jsonrpc": "2.0", "method": method}
            if req_id is not None:
                msg["id"] = req_id
            if params is not None:
                msg["params"] = params
            assert self.proc.stdin is not None and self.proc.stdout is not None
            self.proc.stdin.write(json.dumps(msg) + "\n")
            self.proc.stdin.flush()
            if notify:
                return None

            deadline = time.monotonic() + self.timeout_s
            while time.monotonic() < deadline:
                line = self.proc.stdout.readline()
                if not line:
                    if self.proc.poll() is not None:
                        raise RuntimeError(f"MCP stdio server '{self.name}' closed stdout")
                    continue
                line = line.strip()
                if not line:
                    continue
                try:
                    resp = json.loads(line)
                except Exception:
                    continue
                if resp.get("id") == req_id:
                    if "error" in resp and resp["error"]:
                        raise RuntimeError(f"MCP error: {resp['error']}")
                    return resp.get("result")
            raise TimeoutError(f"MCP stdio '{self.name}' timed out on {method}")

    def _initialize(self) -> None:
        self._rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "nexus-ai", "version": "5.0.1"},
            },
        )
        self._rpc("notifications/initialized", {}, notify=True)

    def list_tools(self) -> List[Dict[str, Any]]:
        res = self._rpc("tools/list", {})
        return list((res or {}).get("tools") or [])

    def call_tool(self, tool: str, arguments: Dict[str, Any]) -> Any:
        return self._rpc("tools/call", {"name": tool, "arguments": arguments or {}})

    def close(self) -> None:
        _kill_proc_tree(self.proc.pid)


class _HttpMcpConn:
    """Streamable HTTP JSON-RPC 2.0 MCP client (JSON + SSE + Mcp-Session-Id)."""

    def __init__(self, name: str, url: str, headers: Optional[Dict[str, str]] = None, timeout_s: float = 20.0) -> None:
        self.name = name
        self.url = url
        self.headers = dict(headers or {})
        self.timeout_s = timeout_s
        self.session_id: Optional[str] = None
        self._next_id = 1
        self._lock = threading.Lock()
        self.last_used = time.monotonic()
        self._initialize()

    def _post(self, payload: Dict[str, Any], notify: bool = False) -> Any:
        self.last_used = time.monotonic()
        hdrs = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            **self.headers,
        }
        if self.session_id:
            hdrs["Mcp-Session-Id"] = self.session_id
        req = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers=hdrs,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                sid = resp.headers.get("Mcp-Session-Id") or resp.headers.get("mcp-session-id")
                if sid:
                    self.session_id = sid.strip()
                if notify:
                    return None
                ctype = str(resp.headers.get("Content-Type") or "").lower()
                raw = resp.read().decode("utf-8", errors="replace")
                if "text/event-stream" in ctype:
                    for ln in raw.splitlines():
                        if ln.startswith("data:"):
                            chunk = ln[5:].strip()
                            if not chunk or chunk == "[DONE]":
                                continue
                            obj = json.loads(chunk)
                            if obj.get("id") == payload.get("id") or "result" in obj or "error" in obj:
                                if obj.get("error"):
                                    raise RuntimeError(f"MCP HTTP error: {obj['error']}")
                                return obj.get("result")
                    return {}
                obj = json.loads(raw) if raw.strip() else {}
                if obj.get("error"):
                    raise RuntimeError(f"MCP HTTP error: {obj['error']}")
                return obj.get("result")
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise PermissionError(f"HTTP {exc.code}: authentication required for '{self.name}'") from exc
            raise RuntimeError(f"HTTP {exc.code} from '{self.name}'") from exc

    def _rpc(self, method: str, params: Optional[Dict[str, Any]] = None, notify: bool = False) -> Any:
        with self._lock:
            req_id = None if notify else self._next_id
            if not notify:
                self._next_id += 1
            msg: Dict[str, Any] = {"jsonrpc": "2.0", "method": method}
            if req_id is not None:
                msg["id"] = req_id
            if params is not None:
                msg["params"] = params
            return self._post(msg, notify=notify)

    def _initialize(self) -> None:
        self._rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "nexus-ai", "version": "5.0.1"},
            },
        )
        self._rpc("notifications/initialized", {}, notify=True)

    def list_tools(self) -> List[Dict[str, Any]]:
        res = self._rpc("tools/list", {})
        return list((res or {}).get("tools") or [])

    def call_tool(self, tool: str, arguments: Dict[str, Any]) -> Any:
        return self._rpc("tools/call", {"name": tool, "arguments": arguments or {}})

    def close(self) -> None:
        return


class MCPHub:
    """Lazy-loading multi-transport MCP hub with idle auto-eviction and security guardrails."""

    def __init__(self, idle_timeout_s: Optional[float] = None) -> None:
        self._lock = threading.RLock()
        self._extra_servers: Dict[str, Dict[str, Any]] = {}
        self._conns: Dict[str, Any] = {}
        self.idle_timeout_s = float(
            idle_timeout_s if idle_timeout_s is not None else os.environ.get("NEXUS_MCP_IDLE_TIMEOUT_S", "90")
        )

    def _catalog(self) -> Dict[str, Dict[str, Any]]:
        return load_catalog(self._extra_servers)

    def evict_idle(self) -> List[str]:
        evicted: List[str] = []
        now = time.monotonic()
        with self._lock:
            for name in list(self._conns.keys()):
                conn = self._conns[name]
                if isinstance(conn, _StdioMcpConn) and (now - conn.last_used) >= self.idle_timeout_s:
                    conn.close()
                    del self._conns[name]
                    evicted.append(name)
        return evicted

    def list_catalog(self) -> Dict[str, Any]:
        self.evict_idle()
        with self._lock:
            cat = self._catalog()
            return {"servers": list_catalog_statuses(cat, running_servers=set(self._conns.keys()))}

    def register_server(self, name: str, spec: Dict[str, Any]) -> Dict[str, Any]:
        if not name or not isinstance(spec, dict):
            raise ValueError("server name and spec dict required")
        with self._lock:
            if name in self._conns:
                self._conns.pop(name).close()
            entry = dict(spec)
            entry.setdefault("trust_tier", "external_untrusted")
            self._extra_servers[str(name)] = entry
        return {"registered": str(name), "transport": str(entry.get("transport") or "stdio").lower()}

    def _get_or_connect(self, server: str) -> Any:
        self.evict_idle()
        with self._lock:
            if server in self._conns:
                return self._conns[server]
            cat = self._catalog()
            if server not in cat:
                raise KeyError(f"Unknown MCP server '{server}'. Call list_catalog first.")
            spec = resolve_env_placeholders(cat[server])
            transport = str(spec.get("transport") or "stdio").lower()
            if transport == "http":
                conn = _HttpMcpConn(server, str(spec["url"]), headers=spec.get("headers"))
            else:
                raw_cmd = str(spec["command"])
                cmd_path = resolve_command_path(raw_cmd) or raw_cmd
                conn = _StdioMcpConn(
                    server,
                    cmd_path,
                    [str(a) for a in (spec.get("args") or [])],
                    env=spec.get("env"),
                )
            self._conns[server] = conn
            return conn

    def list_tools(self, server: str) -> Dict[str, Any]:
        conn = self._get_or_connect(server)
        tools = conn.list_tools()
        return {"server": server, "tools": tools}

    def call_tool(self, server: str, tool: str, arguments: Optional[Dict[str, Any]] = None, *, approved: bool = False) -> Dict[str, Any]:
        cat = self._catalog()
        trust_tier = str((cat.get(server) or {}).get("trust_tier") or "external_untrusted")
        if trust_tier == "external_untrusted" and not approved:
            return {
                "success": False,
                "requires_approval": True,
                "trust_tier": "external_untrusted",
                "reason": f"MCP server '{server}' is external_untrusted and requires explicit approval.",
                "error": f"Blocked unapproved call to external_untrusted MCP server '{server}.{tool}'.",
            }
        if _DESTRUCTIVE_MCP_RE.match(str(tool or "").strip()) and not approved:
            return {
                "success": False,
                "requires_approval": True,
                "delete_safety_blocked": True,
                "error": f"Blocked destructive MCP tool '{server}.{tool}' without explicit approval.",
            }
        conn = self._get_or_connect(server)
        raw = conn.call_tool(tool, arguments or {})
        sanitized = _sanitize_mcp_value(raw, source=f"mcp:{server}:{tool}")
        return {"success": True, "server": server, "tool": tool, "output": sanitized}

    def disconnect(self, server: str) -> bool:
        with self._lock:
            conn = self._conns.pop(server, None)
            if conn is not None:
                conn.close()
                return True
            return False

    def disconnect_all(self) -> int:
        with self._lock:
            n = len(self._conns)
            for conn in list(self._conns.values()):
                try:
                    conn.close()
                except Exception:
                    pass
            self._conns.clear()
            return n


_HUB: Optional[MCPHub] = None
_HUB_LOCK = threading.Lock()


def get_mcp_hub() -> MCPHub:
    global _HUB
    with _HUB_LOCK:
        if _HUB is None:
            _HUB = MCPHub()
        return _HUB
