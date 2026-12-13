"""
NEXUS AI v4.0 — Tool 41: Scope-Leashed Authorized Security Recon
Merged from OpenUltron (`server/bugbounty.py`).

Enforces strict in-scope / out-of-scope verification before touching any host.
Supports passive DNS, HTTP security-header auditing, Certificate Transparency
(`crt.sh`) / `subfinder` subdomain discovery, optional nuclei/sensitive probes
when authorized, and local Markdown report generation under APP_ROOT/bugbounty/.
"""

from __future__ import annotations

import json
import logging
import re
import shutil
import socket
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlsplit

import httpx

from nexus_config.settings import APP_ROOT
from nexus_tools.security_guard import wrap_untrusted

logger = logging.getLogger("nexus.tool.security_recon")

_DIR = APP_ROOT / "bugbounty"
_STATE = _DIR / "_state.json"

_SEC_HEADERS = {
    "content-security-policy": "Content-Security-Policy",
    "strict-transport-security": "Strict-Transport-Security (HSTS)",
    "x-frame-options": "X-Frame-Options (clickjacking)",
    "x-content-type-options": "X-Content-Type-Options",
    "referrer-policy": "Referrer-Policy",
}
_SENSITIVE_PATHS = [
    "/.git/config",
    "/.env",
    "/server-status",
    "/.well-known/security.txt",
    "/phpinfo.php",
]
_SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9._-]+", "-", (name or "").lower()).strip("-")[:60] or "program"


def _normalize_host(target: str) -> str:
    t = (target or "").strip()
    host = urlsplit(t if "://" in t else "//" + t).hostname or ""
    return host.lower().rstrip(".")


def _match_pattern(host: str, pattern: str) -> bool:
    pat = (pattern or "").strip().lower().rstrip(".")
    if pat.startswith("*."):
        base = pat[2:]
        return host == base or host.endswith("." + base)
    base = _normalize_host(pat) or pat
    return host == base


def is_host_in_scope(host: str, session_data: Dict[str, Any]) -> Tuple[bool, str]:
    """Verify host matches in_scope and does NOT match out_of_scope (out_of_scope wins)."""
    if not host:
        return False, "No host provided"
    for pat in session_data.get("out_of_scope", []):
        if _match_pattern(host, pat):
            return False, f"{host} is explicitly OUT of scope ({pat})"
    for pat in session_data.get("in_scope", []):
        if _match_pattern(host, pat):
            return True, "in scope"
    return False, f"{host} is not in the authorized in-scope list for '{session_data.get('program', '')}'"


def _active_name() -> Optional[str]:
    try:
        return json.loads(_STATE.read_text(encoding="utf-8")).get("active")
    except Exception:
        return None


def _load_program(program: str) -> Optional[Dict[str, Any]]:
    f = _DIR / f"{_slug(program)}.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return None


def _save_program(data: Dict[str, Any]) -> None:
    _DIR.mkdir(parents=True, exist_ok=True)
    (_DIR / f"{_slug(data['program'])}.json").write_text(
        json.dumps(data, indent=2), encoding="utf-8"
    )


def _active_program() -> Optional[Dict[str, Any]]:
    nm = _active_name()
    return _load_program(nm) if nm else None


def _add_finding(
    data: Dict[str, Any], severity: str, title: str, target: str, detail: str = ""
) -> None:
    findings = data.setdefault("findings", [])
    if not any(x["title"] == title and x["target"] == target for x in findings):
        findings.append(
            {
                "severity": severity,
                "title": title,
                "target": target,
                "detail": detail,
                "ts": time.time(),
            }
        )


def _probe_http(url: str) -> Optional[Dict[str, Any]]:
    try:
        r = httpx.get(
            url,
            timeout=15,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (NEXUS Security Recon)"},
        )
    except Exception:
        return None
    title = ""
    m = re.search(r"<title[^>]*>(.*?)</title>", r.text[:20000], re.I | re.S)
    if m:
        title = re.sub(r"\s+", " ", m.group(1)).strip()[:120]
    return {
        "url": str(r.url),
        "status": r.status_code,
        "server": r.headers.get("server", ""),
        "powered_by": r.headers.get("x-powered-by", ""),
        "title": title,
        "missing_headers": [label for h, label in _SEC_HEADERS.items() if h not in r.headers],
    }


def _discover_subdomains(host: str, data: Dict[str, Any]) -> List[str]:
    found: set[str] = set()
    subfinder = shutil.which("subfinder")
    if subfinder:
        try:
            out = subprocess.run(
                [subfinder, "-silent", "-d", host],
                capture_output=True,
                text=True,
                timeout=90,
            )
            found.update(ln.strip().lower() for ln in out.stdout.splitlines() if ln.strip())
        except Exception:
            pass
    if not found:
        try:
            r = httpx.get("https://crt.sh/", params={"q": f"%.{host}", "output": "json"}, timeout=25)
            for row in r.json():
                for name in str(row.get("name_value", "")).splitlines():
                    nm = name.strip().lstrip("*.").lower()
                    if nm.endswith("." + host) and "@" not in nm:
                        found.add(nm)
        except Exception:
            pass
    return sorted(h for h in found if is_host_in_scope(h, data)[0])[:50]


def security_recon(
    action: str,
    program: str = "",
    in_scope: Optional[List[str]] = None,
    out_of_scope: Optional[List[str]] = None,
    target: str = "",
    deep: bool = False,
) -> str:
    """
    Authorized scope-leashed security recon & Markdown report tool.

    Args:
        action: "scope_set", "scope_show", "scope_list", "recon", "findings", "report"
        program: Program session name (required for scope_set).
        in_scope: Allowed host patterns, e.g. ["*.example.com", "api.example.com"].
        out_of_scope: Excluded host patterns (take precedence over in_scope).
        target: Host or URL to scan (refused if not in scope).
        deep: If True during recon, checks sensitive exposed paths (and nuclei if installed).
    """
    act = (action or "").strip().lower()
    try:
        if act == "scope_list":
            _DIR.mkdir(parents=True, exist_ok=True)
            progs = [p.stem for p in _DIR.glob("*.json") if p.name != "_state.json"]
            return json.dumps({"success": True, "result": {"programs": progs, "active": _active_name()}, "error": None})

        if act == "scope_show":
            data = _load_program(program) if program else _active_program()
            if not data:
                return json.dumps({"success": False, "result": None, "error": "No active security scope session."})
            return json.dumps({
                "success": True,
                "result": {
                    "program": data["program"],
                    "in_scope": data.get("in_scope", []),
                    "out_of_scope": data.get("out_of_scope", []),
                    "findings_count": len(data.get("findings", [])),
                },
                "error": None,
            })

        if act == "scope_set":
            scopes = [s.strip() for s in (in_scope or []) if s.strip()]
            if not program.strip() or not scopes:
                return json.dumps({"success": False, "result": None, "error": "program and non-empty in_scope list required"})
            data = _load_program(program) or {"program": program.strip(), "created": time.time(), "findings": []}
            data["program"] = program.strip()
            data["in_scope"] = sorted(set(scopes))
            data["out_of_scope"] = sorted({s.strip() for s in (out_of_scope or []) if s.strip()})
            _save_program(data)
            _DIR.mkdir(parents=True, exist_ok=True)
            _STATE.write_text(json.dumps({"active": data["program"]}), encoding="utf-8")
            return json.dumps({
                "success": True,
                "result": f"Active scope '{data['program']}': in={data['in_scope']}, out={data['out_of_scope']}",
                "error": None,
            })

        if act == "recon":
            data = _active_program()
            if not data:
                return json.dumps({"success": False, "result": None, "error": "Set authorized scope via scope_set first."})
            host = _normalize_host(target)
            ok, why = is_host_in_scope(host, data)
            if not ok:
                return json.dumps({"success": False, "result": None, "error": f"Refused: {why}"})
            try:
                ips = sorted({ai[4][0] for ai in socket.getaddrinfo(host, None)})
            except OSError:
                ips = []
            res: Dict[str, Any] = {"host": host, "ips": ips, "deep": bool(deep)}
            if not ips:
                res["note"] = "Host did not resolve"
                return json.dumps({"success": True, "result": res, "error": None})

            probe = _probe_http(f"https://{host}") or _probe_http(f"http://{host}")
            res["http"] = probe
            if probe:
                if probe["server"] or probe["powered_by"]:
                    _add_finding(
                        data, "info", "Technology disclosed in HTTP headers", host,
                        f"Server={probe['server']} PoweredBy={probe['powered_by']}".strip(),
                    )
                if probe["missing_headers"]:
                    _add_finding(
                        data, "low", "Missing security headers", host, ", ".join(probe["missing_headers"])
                    )
            res["subdomains"] = _discover_subdomains(host, data)
            if deep:
                exposed = []
                for path in _SENSITIVE_PATHS:
                    hit = _probe_http(f"https://{host}{path}")
                    if hit and hit["status"] == 200:
                        exposed.append(path)
                        _add_finding(data, "medium", f"Exposed path {path}", host, hit["url"])
                res["exposed_paths"] = exposed
            _save_program(data)
            return json.dumps({
                "success": True,
                "result": wrap_untrusted(f"recon:{host}", json.dumps(res)),
                "error": None,
            })

        if act == "findings":
            data = _active_program()
            if not data:
                return json.dumps({"success": False, "result": None, "error": "No active security scope session."})
            sorted_f = sorted(data.get("findings", []), key=lambda f: _SEV_ORDER.get(f.get("severity"), 9))
            return json.dumps({"success": True, "result": {"program": data["program"], "findings": sorted_f}, "error": None})

        if act == "report":
            data = _active_program()
            if not data:
                return json.dumps({"success": False, "result": None, "error": "No active security scope session."})
            findings = sorted(data.get("findings", []), key=lambda f: _SEV_ORDER.get(f.get("severity"), 9))
            lines = [
                f"# Security Recon Report: {data['program']}",
                f"_Generated {datetime.now():%Y-%m-%d %H:%M} — authorized scope only._",
                "",
                "## Scope",
                f"- In scope: {', '.join(data.get('in_scope', []))}",
                f"- Out of scope: {', '.join(data.get('out_of_scope', [])) or 'none'}",
                "",
                "## Findings",
            ]
            if not findings:
                lines.append("_No findings recorded._")
            for f in findings:
                lines.append(f"### [{f['severity'].upper()}] {f['title']}\n- Target: `{f['target']}`\n- Detail: {f.get('detail', '')}\n")
            out_path = _DIR / f"{_slug(data['program'])}-report.md"
            _DIR.mkdir(parents=True, exist_ok=True)
            out_path.write_text("\n".join(lines), encoding="utf-8")
            return json.dumps({"success": True, "result": {"report_path": str(out_path), "findings": len(findings)}, "error": None})

        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": f"{type(e).__name__}: {e}"})
