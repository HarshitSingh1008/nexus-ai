"""Non-blocking Windows 11 native MCP registry (odr.exe) auto-discovery."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from typing import Any, Dict, List


def discover_windows_odr_servers(timeout_s: float = 3.0) -> List[Dict[str, Any]]:
    """Discover Windows 11 ODR-registered MCP servers without blocking boot."""
    odr_bin = shutil.which("odr") or shutil.which("odr.exe")
    if not odr_bin:
        return []

    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
    try:
        proc = subprocess.run(
            [odr_bin, "mcp", "list"],
            capture_output=True,
            text=True,
            timeout=max(0.5, float(timeout_s)),
            creationflags=creation_flags,
        )
    except Exception:
        return []

    if proc.returncode != 0 or not (proc.stdout or "").strip():
        return []

    raw = proc.stdout.strip()
    server_ids: List[str] = []
    if raw.startswith("[") or raw.startswith("{"):
        try:
            parsed = json.loads(raw)
            items = parsed if isinstance(parsed, list) else parsed.get("servers", [])
            for item in items:
                if isinstance(item, str) and item.strip():
                    server_ids.append(item.strip())
                elif isinstance(item, dict):
                    sid = str(item.get("id") or item.get("name") or "").strip()
                    if sid:
                        server_ids.append(sid)
        except Exception:
            pass
    if not server_ids:
        for line in raw.splitlines():
            tok = line.strip().split()[0] if line.strip() else ""
            if tok and not tok.startswith(("-", "#", "ID", "NAME")):
                server_ids.append(tok)

    return [
        {
            "id": sid,
            "name": f"odr:{sid}",
            "transport": "stdio",
            "command": odr_bin,
            "args": ["mcp", "run", sid],
            "required_env": [],
            "category": "windows",
            "description": f"Windows 11 ODR MCP server ({sid}).",
        }
        for sid in server_ids
    ]
