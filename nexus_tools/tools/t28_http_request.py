"""
NEXUS AI v4.0 — Tool 28: SSRF-Protected HTTP Request Tool
Inspired by OpenJarvis http_request tool.
"""

import ipaddress
import json
import socket
from typing import Any, Dict, Optional
import urllib.parse

import httpx

_ALLOWED_METHODS = frozenset({"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD"})
_MAX_RESPONSE_BYTES = 1_048_576


def check_ssrf(url: str) -> Optional[str]:
    """Return an error message if URL targets a loopback, private, or link-local IP."""
    try:
        parsed = urllib.parse.urlparse(url)
    except Exception:
        return "Invalid URL"
    if parsed.scheme not in ("http", "https"):
        return f"Unsupported URL scheme '{parsed.scheme}'"
    host = parsed.hostname
    if not host:
        return "URL missing hostname"
    if host.lower() in ("localhost", "localhost.localdomain"):
        return "Blocked request to localhost"
    try:
        infos = socket.getaddrinfo(host, None)
        for _, _, _, _, sockaddr in infos:
            ip = ipaddress.ip_address(sockaddr[0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return f"Blocked request to non-public address ({ip})"
    except socket.gaierror:
        return f"Could not resolve hostname '{host}'"
    return None


def http_request(
    url: str,
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    body: Optional[str] = None,
    timeout: int = 30,
) -> str:
    """
    Make an HTTP/HTTPS request (GET, POST, PUT, DELETE, PATCH, HEAD) with SSRF protection.

    Args:
        url: Target HTTP or HTTPS URL.
        method: HTTP method (default GET).
        headers: Optional dictionary of HTTP request headers.
        body: Optional request body string.
        timeout: Timeout in seconds (1-60).

    Returns:
        JSON string with keys: success, result, error.
    """
    if not url:
        return json.dumps({"success": False, "result": None, "error": "URL is required"})

    meth = (method or "GET").upper()
    if meth not in _ALLOWED_METHODS:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Unsupported method '{meth}'. Allowed: {sorted(_ALLOWED_METHODS)}",
        })

    ssrf_err = check_ssrf(url)
    if ssrf_err:
        return json.dumps({"success": False, "result": None, "error": ssrf_err})

    timeout = max(1, min(int(timeout), 60))
    try:
        with httpx.Client(timeout=timeout, follow_redirects=False) as client:
            current_url = url
            for _ in range(5):
                resp = client.request(meth, current_url, headers=headers or {}, content=body)
                if resp.is_redirect and resp.headers.get("location"):
                    next_url = urllib.parse.urljoin(current_url, resp.headers["location"])
                    redir_err = check_ssrf(next_url)
                    if redir_err:
                        return json.dumps({"success": False, "result": None, "error": f"Redirect blocked: {redir_err}"})
                    current_url = next_url
                    continue
                break

        content = resp.text[:_MAX_RESPONSE_BYTES]
        return json.dumps({
            "success": resp.status_code < 400,
            "result": {
                "status_code": resp.status_code,
                "url": str(resp.url),
                "headers": dict(list(resp.headers.items())[:20]),
                "body": content,
            },
            "error": None if resp.status_code < 400 else f"HTTP {resp.status_code}",
        })
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
