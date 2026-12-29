"""8-Server Lazy-Loaded MCP Catalog (zero subprocesses spawned at boot)."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

_ENV_RE = re.compile(r"\$\{([A-Za-z0-9_]+)\}")

DEFAULT_MCP_SERVERS: Dict[str, Dict[str, Any]] = {
    "github": {
        "transport": "http",
        "url": "https://api.githubcopilot.com/mcp/",
        "headers": {"Authorization": "Bearer ${GITHUB_PERSONAL_ACCESS_TOKEN}"},
        "required_env": ["GITHUB_PERSONAL_ACCESS_TOKEN"],
        "category": "dev",
        "trust_tier": "builtin_local",
        "description": "GitHub Copilot MCP (repos, issues, PRs, code search).",
    },
    "context7": {
        "transport": "http",
        "url": "https://mcp.context7.com/mcp",
        "headers": {"Authorization": "Bearer ${CONTEXT7_API_KEY}"},
        "required_env": [],
        "category": "docs",
        "trust_tier": "builtin_readonly",
        "description": "Up-to-date library & API documentation lookup.",
    },
    "notion": {
        "transport": "http",
        "url": "https://mcp.notion.com/mcp",
        "headers": {},
        "required_env": [],
        "category": "workspace",
        "trust_tier": "builtin_local",
        "description": "Notion pages, databases, and workspace search.",
    },
    "google_workspace": {
        "transport": "stdio",
        "command": "uvx",
        "args": ["workspace-mcp"],
        "required_env": [],
        "category": "workspace",
        "trust_tier": "builtin_local",
        "description": "Google Drive, Docs, Sheets, Calendar, and Gmail MCP.",
    },
    "serena": {
        "transport": "stdio",
        "command": "uvx",
        "args": ["--from", "git+https://github.com/oraios/serena", "serena", "start-mcp-server", "--context", "ide-assistant"],
        "required_env": [],
        "category": "code",
        "trust_tier": "builtin_local",
        "description": "Semantic codebase symbol navigation and refactoring.",
    },
    "blender": {
        "transport": "stdio",
        "command": "uvx",
        "args": ["mcp-for-blender"],
        "required_env": [],
        "category": "3d",
        "trust_tier": "builtin_local",
        "description": "Blender 3D scene construction, modeling, and rendering.",
    },
    "sqlite": {
        "transport": "stdio",
        "command": "uvx",
        "args": ["mcp-server-sqlite", "--db-path", "${SQLITE_DB_PATH}"],
        "required_env": [],
        "category": "data",
        "trust_tier": "builtin_local",
        "description": "Local SQLite database inspection and SQL queries.",
    },
    "postgres": {
        "transport": "stdio",
        "command": "uvx",
        "args": ["postgres-mcp", "--access-mode=restricted"],
        "required_env": ["DATABASE_URI"],
        "category": "data",
        "trust_tier": "builtin_readonly",
        "description": "Restricted read/explain Postgres database MCP.",
    },
    "chrome-devtools": {
        "transport": "stdio",
        "command": "npx",
        "args": [
            "-y",
            "chrome-devtools-mcp@latest",
            "--autoConnect",
            "--no-usage-statistics",
            "--no-performance-crux",
        ],
        "env": {
            "CHROME_DEVTOOLS_MCP_NO_USAGE_STATISTICS": "1",
            "CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS": "1",
        },
        "required_env": [],
        "category": "browser",
        "trust_tier": "builtin_local",
        "description": "Real signed-in Chrome DevTools MCP (--autoConnect). Enable Remote Debugging at chrome://inspect/#remote-debugging in Chrome and click Allow.",
    },
}


def get_catalog_path() -> Path:
    return Path.home() / ".nexus_ai" / "mcp_servers.json"


def _default_env_value(key: str) -> str:
    val = os.environ.get(key, "").strip()
    if val:
        return val
    if key == "SQLITE_DB_PATH":
        return str(Path.home() / ".nexus_ai" / "nexus_local.db")
    try:
        from dotenv import dotenv_values
        env_file = Path.home() / ".nexus_ai" / ".env"
        if env_file.is_file():
            return str(dotenv_values(env_file).get(key) or "").strip()
    except Exception:
        pass
    return ""


def resolve_env_placeholders(val: Any) -> Any:
    """Resolve ${ENV_VAR} placeholders dynamically from os.environ (never stored in code)."""
    if isinstance(val, str):
        return _ENV_RE.sub(lambda m: _default_env_value(m.group(1)), val)
    if isinstance(val, list):
        return [resolve_env_placeholders(x) for x in val]
    if isinstance(val, dict):
        out: Dict[str, Any] = {}
        for k, v in val.items():
            resolved = resolve_env_placeholders(v)
            if isinstance(v, str) and "${" in v and not str(resolved).replace("Bearer ", "").strip():
                continue
            out[k] = resolved
        return out
    return val


def load_catalog(extra_servers: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, Dict[str, Any]]:
    """Load default 8 servers merged with ~/.nexus_ai/mcp_servers.json (auto-seeding if missing)."""
    catalog: Dict[str, Dict[str, Any]] = {k: dict(v) for k, v in DEFAULT_MCP_SERVERS.items()}
    cfg_path = get_catalog_path()
    try:
        if not cfg_path.exists():
            cfg_path.parent.mkdir(parents=True, exist_ok=True)
            cfg_path.write_text(json.dumps({"servers": DEFAULT_MCP_SERVERS}, indent=2), encoding="utf-8")
        else:
            raw = json.loads(cfg_path.read_text(encoding="utf-8"))
            user_servers = raw.get("servers", raw) if isinstance(raw, dict) else {}
            if isinstance(user_servers, dict):
                for name, spec in user_servers.items():
                    if isinstance(spec, dict):
                        merged = dict(spec)
                        if str(name) in DEFAULT_MCP_SERVERS and "trust_tier" not in merged:
                            merged["trust_tier"] = DEFAULT_MCP_SERVERS[str(name)]["trust_tier"]
                        catalog[str(name)] = merged
    except Exception:
        pass
    if extra_servers:
        for name, spec in extra_servers.items():
            catalog[str(name)] = dict(spec)
    return catalog


def resolve_command_path(cmd: str) -> Optional[str]:
    """Resolve executable from PATH, venv, frozen app, or ~/.local/bin / ~/.cargo/bin."""
    c = str(cmd or "").strip()
    if not c:
        return None
    if Path(c).exists():
        return str(Path(c))
    search_dirs = [
        Path(sys.executable).parent,
        Path.home() / ".local" / "bin",
        Path.home() / ".cargo" / "bin",
        Path(__file__).resolve().parents[1] / "venv" / "Scripts",
    ]
    for base in search_dirs:
        for cand_name in (c, f"{c}.exe", f"{c}.cmd"):
            cand = base / cand_name
            if cand.exists():
                return str(cand)
    return shutil.which(c) or (shutil.which(f"{c}.cmd") if sys.platform == "win32" else None)


def inspect_server_status(
    name: str,
    spec: Dict[str, Any],
    *,
    running_servers: Optional[set[str]] = None,
) -> Dict[str, Any]:
    """Check server readiness (ready / needs_auth / missing_runtime / running) with zero subprocesses."""
    req_env = [str(e) for e in (spec.get("required_env") or [])]
    missing_env = [e for e in req_env if not _default_env_value(e)]
    if running_servers and name in running_servers:
        status = "running"
    else:
        transport = str(spec.get("transport") or "stdio").lower()
        if transport == "stdio":
            cmd = str(spec.get("command") or "").strip()
            has_cmd = bool(resolve_command_path(cmd))
            if not has_cmd:
                status = "missing_runtime"
            elif missing_env:
                status = "needs_auth"
            else:
                status = "ready"
        else:
            status = "needs_auth" if missing_env else "ready"
    return {
        "name": name,
        "transport": str(spec.get("transport") or "stdio").lower(),
        "category": str(spec.get("category") or "general"),
        "trust_tier": str(spec.get("trust_tier") or "external_untrusted"),
        "status": status,
        "required_env": req_env,
        "missing_env": missing_env,
        "description": str(spec.get("description") or ""),
    }


def list_catalog_statuses(
    catalog: Dict[str, Dict[str, Any]],
    *,
    running_servers: Optional[set[str]] = None,
) -> List[Dict[str, Any]]:
    return [inspect_server_status(k, v, running_servers=running_servers) for k, v in catalog.items()]


def discover_odr_catalog(timeout_s: float = 3.0) -> Dict[str, Dict[str, Any]]:
    """Return lazy Windows 11 ODR MCP server entries without blocking boot."""
    try:
        from nexus_mcp.odr_discovery import discover_windows_odr_servers

        return {s["name"]: s for s in discover_windows_odr_servers(timeout_s=timeout_s)}
    except Exception:
        return {}
