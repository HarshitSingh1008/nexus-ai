"""
NEXUS AI v4.0 — Tool 05: Playwright browser automation with Opera GX support.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides headless and headed browser automation via Playwright:
navigate, click, type, extract, screenshot, and execute JavaScript.
Supports Opera GX for user-visible automation.

Upgrade #4: CDP attach to running Chromium/Chrome/Edge/Electron, debug browser launch.
"""

from concurrent.futures import ThreadPoolExecutor
import glob
import json
import logging
import os
import subprocess
import threading
import time
from typing import Optional, List, Dict, Any

import httpx

logger = logging.getLogger("nexus.tool.browser_ghost")

# ─── Constants ────────────────────────────────────────────────────────────────
BROWSER_TIMEOUT: int = 30000  # milliseconds

# Opera GX path (Windows)
OPERA_GX_PATH = os.path.expanduser(r"~\AppData\Local\Programs\Opera GX\opera.exe")

# CDP configuration
DEFAULT_CDP_URL = "http://127.0.0.1:9222"
CDP_PROBE_TIMEOUT = 0.3  # 300ms fast probe


def _find_fallback_browser_exe(headless: bool) -> Optional[str]:
    """Locate an existing Playwright Chromium/headless shell or system browser executable."""
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        pw_root = os.path.join(local_app, "ms-playwright")
        if headless:
            shells = sorted(glob.glob(os.path.join(pw_root, "chromium_headless_shell-*", "chrome-headless-shell-win64", "chrome-headless-shell.exe")), reverse=True)
            if shells:
                return shells[0]
        chromes = sorted(glob.glob(os.path.join(pw_root, "chromium-*", "chrome-win*", "chrome.exe")), reverse=True)
        if chromes:
            return chromes[0]
    for candidate in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ):
        if os.path.exists(candidate):
            return candidate
    return None


def _find_browser_executable() -> Optional[str]:
    return _find_fallback_browser_exe(headless=False)


def _probe_cdp_endpoint(cdp_url: str) -> bool:
    """Fast 300ms probe of CDP endpoint /json/version."""
    try:
        with httpx.Client(timeout=CDP_PROBE_TIMEOUT) as client:
            resp = client.get(f"{cdp_url.rstrip('/')}/json/version")
            return resp.status_code == 200
    except Exception:
        return False


def _format_axtree(node: Dict[str, Any], depth: int = 0, max_depth: int = 10) -> str:
    """Format Playwright accessibility tree node into compact indented text (OpenUltron browser_axtree)."""
    if not node or depth >= max_depth:
        return ""
    indent = "  " * depth
    role = node.get("role", "unknown")
    name = node.get("name", "")
    value = node.get("value", "")
    parts = [f"{indent}[{role}]"]
    if name:
        parts.append(f' "{name}"')
    if value:
        parts.append(f" value={value}")
    lines = ["".join(parts)]
    for child in node.get("children", []) or []:
        ct = _format_axtree(child, depth + 1, max_depth)
        if ct:
            lines.append(ct)
    return "\n".join(lines)


def _locate_semantic(page, selector_or_text: str):
    """Locate a clickable button/link/menuitem/tab/text semantically (OpenUltron browser_control)."""
    import re as _re

    pat = _re.compile(_re.escape(selector_or_text), _re.I)
    for loc in (
        page.get_by_role("button", name=pat),
        page.get_by_role("link", name=pat),
        page.get_by_role("menuitem", name=pat),
        page.get_by_role("tab", name=pat),
        page.get_by_text(pat),
    ):
        try:
            if loc.count():
                return loc.first
        except Exception:
            pass
    return None


def _locate_input_semantic(page, field: str):
    """Locate an input field semantically by label/placeholder/role (OpenUltron browser_control)."""
    import re as _re

    pat = _re.compile(_re.escape(field), _re.I)
    for loc in (
        page.get_by_label(pat),
        page.get_by_placeholder(pat),
        page.get_by_role("textbox", name=pat),
        page.get_by_role("searchbox", name=pat),
        page.get_by_role("combobox", name=pat),
    ):
        try:
            if loc.count():
                return loc.first
        except Exception:
            pass
    return None


class _BrowserSession:
    """Persistent Playwright browser session pinned to a single dedicated worker thread."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="nexus-playwright")
        self._pw = None
        self._browser = None
        self._context = None
        self._page = None
        self._headless: Optional[bool] = None
        self._use_opera_gx: Optional[bool] = None
        self._persistent: Optional[bool] = None
        self._cdp_attached: bool = False
        self._cdp_url: Optional[str] = None

    def run(self, fn):
        """Execute fn on the dedicated Playwright thread."""
        with self._lock:
            return self._executor.submit(fn).result()

    def ensure_page(self, headless: bool = True, use_opera_gx: bool = False, persistent: bool = False, use_real_browser: bool = True, cdp_url: Optional[str] = None):
        from playwright.sync_api import sync_playwright
        from nexus_config.settings import APP_ROOT

        # Relaunch if browser mode changed or page/browser was closed
        if self._page is not None:
            try:
                if (
                    not self._page.is_closed()
                    and self._headless == headless
                    and self._use_opera_gx == use_opera_gx
                    and self._persistent == persistent
                    and self._cdp_attached == (cdp_url is not None)
                    and self._cdp_url == cdp_url
                ):
                    return self._page
            except Exception:
                pass
            self.close()

        try:
            self._pw = sync_playwright().start()
            executable_path = None
            
            # CDP attach mode
            if cdp_url and use_real_browser:
                logger.info(f"Attempting CDP attach to {cdp_url}")
                try:
                    if not _probe_cdp_endpoint(cdp_url):
                        raise RuntimeError("CDP endpoint unavailable")
                    self._browser = self._pw.chromium.connect_over_cdp(cdp_url)
                    self._cdp_attached = True
                    self._cdp_url = cdp_url
                    
                    # ALWAYS reuse contexts[0] - NEVER create new context
                    if self._browser.contexts:
                        self._context = self._browser.contexts[0]
                    else:
                        # This shouldn't happen with a running browser, but handle gracefully
                        self._context = self._browser.new_context(
                            viewport={"width": 1280, "height": 720},
                        )
                    
                    # Get existing page or create new one in existing context
                    if self._context.pages:
                        self._page = self._context.pages[0]
                    else:
                        self._page = self._context.new_page()
                    
                    logger.info("Successfully attached to running browser via CDP")
                    self._headless = headless
                    self._use_opera_gx = use_opera_gx
                    self._persistent = persistent
                    return self._page
                except Exception as e:
                    logger.warning(f"CDP attach failed: {e}, falling back to launch")
                    self.close()
                    # Fall through to launch mode

            # Launch mode (fallback or explicit)
            if use_opera_gx and not headless:
                if os.path.exists(OPERA_GX_PATH):
                    executable_path = OPERA_GX_PATH
                    logger.info(f"Using Opera GX at {OPERA_GX_PATH}")
                else:
                    logger.warning(f"Opera GX not found at {OPERA_GX_PATH}, falling back to Chromium")

            launch_args = [
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--hide-crash-restore-bubble",
            ]
            if persistent:
                profile_dir = APP_ROOT / "browser_profile"
                profile_dir.mkdir(parents=True, exist_ok=True)
                try:
                    self._context = self._pw.chromium.launch_persistent_context(
                        str(profile_dir),
                        headless=headless,
                        executable_path=executable_path,
                        args=launch_args,
                        viewport={"width": 1280, "height": 720},
                    )
                except Exception as launch_err:
                    fallback_exe = _find_fallback_browser_exe(headless=headless)
                    if fallback_exe:
                        self._context = self._pw.chromium.launch_persistent_context(
                            str(profile_dir),
                            headless=headless,
                            executable_path=fallback_exe,
                            args=launch_args,
                            viewport={"width": 1280, "height": 720},
                        )
                    else:
                        raise launch_err
                for extra in self._context.pages[1:]:
                    try:
                        extra.close()
                    except Exception:
                        pass
                self._page = self._context.pages[0] if self._context.pages else self._context.new_page()
            else:
                try:
                    self._browser = self._pw.chromium.launch(
                        headless=headless,
                        executable_path=executable_path,
                        args=launch_args,
                    )
                except Exception as launch_err:
                    if executable_path is None:
                        fallback_exe = _find_fallback_browser_exe(headless=headless)
                        if fallback_exe:
                            logger.info("Using fallback browser executable: %s", fallback_exe)
                            self._browser = self._pw.chromium.launch(
                                headless=headless,
                                executable_path=fallback_exe,
                                args=launch_args,
                            )
                        else:
                            raise launch_err
                    else:
                        raise launch_err

                self._context = self._browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    viewport={"width": 1280, "height": 720},
                )
                self._page = self._context.new_page()

            self._context.on("page", lambda p: setattr(self, "_page", p))
            self._headless = headless
            self._use_opera_gx = use_opera_gx
            self._persistent = persistent
            self._cdp_attached = False
            self._cdp_url = None
            return self._page
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        # If CDP attached, detach cleanly WITHOUT closing user's browser
        if self._cdp_attached and self._browser:
            try:
                # Just disconnect from CDP - don't close the browser
                self._browser.close()
                logger.info("Detached from CDP browser (user's browser left running)")
            except Exception:
                pass
        else:
            # Normal close for launched browsers
            for obj_name in ("_context", "_browser"):
                obj = getattr(self, obj_name, None)
                if obj is not None:
                    try:
                        obj.close()
                    except Exception:
                        pass
                    setattr(self, obj_name, None)
        if self._pw is not None:
            try:
                self._pw.stop()
            except Exception:
                pass
            self._pw = None
        self._page = None
        self._headless = None
        self._use_opera_gx = None
        self._persistent = None
        self._cdp_attached = False
        self._cdp_url = None


_SESSION = _BrowserSession()

_INSPECT_JS = """() => {
  const cssSelector = (el) => {
    if (el.id) return '#' + CSS.escape(el.id);
    if (el.getAttribute('name')) {
      return el.tagName.toLowerCase() + '[name="' + el.getAttribute('name').replace(/"/g, '\\"') + '"]';
    }
    if (el.getAttribute('placeholder')) {
      return el.tagName.toLowerCase() + '[placeholder="' + el.getAttribute('placeholder').replace(/"/g, '\\"') + '"]';
    }
    if (el.getAttribute('aria-label')) {
      return el.tagName.toLowerCase() + '[aria-label="' + el.getAttribute('aria-label').replace(/"/g, '\\"') + '"]';
    }
    const cls = (el.className && typeof el.className === 'string')
      ? el.className.trim().split(/\\s+/).filter(Boolean).slice(0, 2).map(c => '.' + CSS.escape(c)).join('')
      : '';
    return el.tagName.toLowerCase() + cls;
  };
  const labelFor = (el) => {
    if (el.id) {
      const lbl = document.querySelector('label[for="' + CSS.escape(el.id) + '"]');
      if (lbl) return lbl.innerText.trim();
    }
    const parentLbl = el.closest('label');
    if (parentLbl) return parentLbl.innerText.trim().slice(0, 80);
    return el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.getAttribute('name') || '';
  };
  const fields = Array.from(document.querySelectorAll('input, textarea, select')).slice(0, 60).map(el => ({
    tag: el.tagName.toLowerCase(),
    type: el.getAttribute('type') || (el.tagName.toLowerCase() === 'textarea' ? 'textarea' : el.tagName.toLowerCase()),
    name: el.getAttribute('name') || '',
    id: el.id || '',
    label: labelFor(el),
    placeholder: el.getAttribute('placeholder') || '',
    value: (el.type === 'password') ? '[REDACTED]' : (el.value || '').slice(0, 100),
    selector: cssSelector(el),
  }));
  const buttons = Array.from(document.querySelectorAll('button, input[type="submit"], input[type="button"], [role="button"]')).slice(0, 40).map(el => ({
    text: (el.innerText || el.value || el.getAttribute('aria-label') || '').trim().slice(0, 80),
    type: el.getAttribute('type') || 'button',
    selector: cssSelector(el),
  }));
  return {
    title: document.title,
    url: location.href,
    text_preview: (document.body ? document.body.innerText : '').trim().slice(0, 2000),
    fields,
    buttons,
  };
}"""


def browser_ghost(
    action: str,
    url: Optional[str] = None,
    selector: Optional[str] = None,
    text: Optional[str] = None,
    javascript: Optional[str] = None,
    fields: Optional[Dict[str, str]] = None,
    headless: bool = True,
    wait_seconds: float = 1.0,
    use_opera_gx: bool = False,
    persistent: Optional[bool] = None,
    files: Optional[List[str]] = None,
    max_depth: int = 10,
    use_real_browser: bool = True,
) -> str:
    """
    Control a persistent browser session to navigate, inspect forms/AXTree, upload files, fill forms, click, and extract web content.
    
    Use this tool when: The user needs to interact with a web page, fill out web forms,
    upload files, click buttons, inspect the Accessibility Tree, run JavaScript, or reuse saved logins.
    
    Args:
        action: One of: "open", "navigate", "inspect", "axtree", "fill_form", "click",
                "type", "select", "check", "press_key", "upload_files", "extract",
                "screenshot", "execute_js", "get_html", "wait", "close",
                "cdp_status", "launch_debug_browser"
        url: Target URL (required for "open" / "navigate" actions).
        selector: CSS selector OR visible text/label fallback for element targeting.
        text: Text to type, option value for "select", key name for "press_key", or JSON dict for "fill_form".
        javascript: JavaScript code to execute (for "execute_js" action).
        fields: Dict mapping CSS selectors or field labels to values for "fill_form" action.
        headless: Run browser in headless mode (defaults to False for "open").
        wait_seconds: Seconds to wait after action before returning.
        use_opera_gx: If True, launches Opera GX browser (requires headed mode).
        persistent: Keep persistent browser profile across sessions (defaults True for "open").
        files: List of file paths for "upload_files".
        max_depth: Max depth for "axtree" snapshot (default 10).
        use_real_browser: If True (default), try to attach to running browser via CDP before launching new.
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Action-specific result data.
          - error (str or null): Error message if failed.
    
    Examples:
        >>> browser_ghost("navigate", url="https://example.com/form")
        >>> browser_ghost("inspect")
        >>> browser_ghost("fill_form", fields={"#name": "Alex", "#email": "alex@example.com"})
        >>> browser_ghost("click", selector="button[type='submit']")
        >>> browser_ghost("close")
    """
    try:
        from playwright.sync_api import TimeoutError as PwTimeout

        act = (action or "").strip().lower()
        
        # CDP status check
        if act == "cdp_status":
            cdp_url = os.environ.get("NEXUS_CDP_URL", DEFAULT_CDP_URL)
            reachable = _probe_cdp_endpoint(cdp_url)
            return json.dumps({
                "success": True,
                "result": {
                    "cdp_url": cdp_url,
                    "reachable": reachable,
                    "message": "CDP endpoint reachable" if reachable else "CDP endpoint not reachable (browser not running with --remote-debugging-port=9222)"
                },
                "error": None
            })
        
        # Launch debug browser with dedicated profile
        if act == "launch_debug_browser":
            from nexus_config.settings import APP_ROOT
            cdp_profile = APP_ROOT / "cdp_profile"
            cdp_profile.mkdir(parents=True, exist_ok=True)
            
            # Get CDP URL from env or use default
            cdp_url = os.environ.get("NEXUS_CDP_URL", DEFAULT_CDP_URL)
            port = cdp_url.split(":")[-1] if ":" in cdp_url else "9222"

            browser_exe = _find_browser_executable()
            if not browser_exe:
                return json.dumps({
                    "success": False,
                    "result": None,
                    "error": "Chrome or Edge executable not found",
                    "verified": False,
                })
            try:
                subprocess.Popen(
                    [
                        browser_exe,
                        f"--remote-debugging-port={port}",
                        f"--user-data-dir={str(cdp_profile)}",
                        "--no-first-run",
                        "--no-default-browser-check",
                        "--disable-blink-features=AutomationControlled",
                    ],
                    cwd=str(cdp_profile),
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    close_fds=True,
                )
                # Don't close - let user use it
                return json.dumps({
                    "success": True,
                    "result": {
                        "message": f"Debug browser launched with CDP on port {port}",
                        "cdp_url": f"http://127.0.0.1:{port}",
                        "user_data_dir": str(cdp_profile),
                        "note": "Browser will stay open. Use cdp_status to verify connection."
                    },
                    "error": None
                })
            except Exception as e:
                return json.dumps({
                    "success": False,
                    "result": None,
                    "error": f"Failed to launch debug browser: {e}"
                })

        if act == "close":
            _SESSION.run(lambda: _SESSION.close())
            return json.dumps({"success": True, "result": "Browser closed", "error": None})

        # "open" defaults to visible persistent browser unless caller explicitly passed headless/persistent
        effective_headless = False if (act == "open" and headless is True and not use_opera_gx) else headless
        if use_opera_gx:
            effective_headless = False
        effective_persistent = (act == "open") if persistent is None else bool(persistent)
        
        # Get CDP URL from env
        cdp_url = os.environ.get("NEXUS_CDP_URL", DEFAULT_CDP_URL) if use_real_browser else None

        def _exec_on_browser_thread():
            page = _SESSION.ensure_page(
                headless=effective_headless,
                use_opera_gx=use_opera_gx,
                persistent=effective_persistent,
                use_real_browser=use_real_browser,
                cdp_url=cdp_url,
            )
            result: Any = None

            if act in ("navigate", "open"):
                if not url:
                    return json.dumps({"success": False, "result": None, "error": "URL required for navigate/open action"})
                page.goto(url, wait_until="domcontentloaded", timeout=BROWSER_TIMEOUT)
                try:
                    page.wait_for_load_state("networkidle", timeout=1500)
                except Exception:
                    pass
                if act == "open":
                    try:
                        page.bring_to_front()
                    except Exception:
                        pass
                if wait_seconds:
                    page.wait_for_timeout(int(wait_seconds * 1000))
                result = {"title": page.title(), "url": page.url}

            elif act == "inspect":
                result = page.evaluate(_INSPECT_JS)

            elif act == "axtree":
                snapshot = None
                try:
                    if hasattr(page, "accessibility"):
                        snapshot = page.accessibility.snapshot()
                except Exception:
                    snapshot = None
                if snapshot:
                    result = _format_axtree(snapshot, max_depth=max(1, min(int(max_depth or 10), 20)))
                else:
                    # Fallback to Playwright AriaSnapshot or DOM role summary
                    try:
                        result = page.locator("body").aria_snapshot()
                    except Exception:
                        result = page.evaluate(_INSPECT_JS)

            elif act == "upload_files":
                paths = list(files or ([] if not text else [text]))
                if not paths:
                    return json.dumps({"success": False, "result": None, "error": "files list or file path required"})
                existing = [p for p in paths if os.path.exists(p)]
                if not existing:
                    return json.dumps({"success": False, "result": None, "error": "None of the specified upload files exist on disk"})
                loc = page.locator(selector or 'input[type="file"]').first
                loc.set_input_files(existing, timeout=BROWSER_TIMEOUT)
                result = {"uploaded": len(existing), "files": existing[:10]}

            elif act == "fill_form":
                import re as _re
                field_map = fields
                if field_map is None and text:
                    field_map = json.loads(text)
                if not isinstance(field_map, dict) or not field_map:
                    return json.dumps({"success": False, "result": None, "error": "fields dict required for fill_form action"})
                filled = []
                for sel, val in field_map.items():
                    if _re.search(r"pass(word|code)|\bpin\b|otp|cvv|card", str(sel), _re.I):
                        continue
                    el = page.locator(sel).first
                    try:
                        if el.count() == 0:
                            el = _locate_input_semantic(page, sel) or el
                    except Exception:
                        el = _locate_input_semantic(page, sel) or el
                    tag = el.evaluate("e => e.tagName.toLowerCase()")
                    etype = (el.get_attribute("type") or "").lower()
                    if etype == "password":
                        continue
                    if tag == "select":
                        el.select_option(str(val), timeout=BROWSER_TIMEOUT)
                    elif etype in ("checkbox", "radio"):
                        if str(val).lower() in ("true", "1", "yes", "on", "checked"):
                            el.check(timeout=BROWSER_TIMEOUT)
                        else:
                            el.uncheck(timeout=BROWSER_TIMEOUT)
                    else:
                        el.fill(str(val), timeout=BROWSER_TIMEOUT)
                    filled.append(sel)
                if wait_seconds:
                    page.wait_for_timeout(int(wait_seconds * 1000))
                result = {"filled": filled, "url": page.url}

            elif act == "click":
                target_sel = selector or text
                if not target_sel:
                    return json.dumps({"success": False, "result": None, "error": "Selector or visible text required for click action"})
                loc = None
                try:
                    css_loc = page.locator(target_sel)
                    if css_loc.count() > 0:
                        loc = css_loc.first
                except Exception:
                    loc = None
                if loc is None:
                    loc = _locate_semantic(page, target_sel)
                if loc is None:
                    return json.dumps({"success": False, "result": None, "error": f"Could not find element '{target_sel}' on page"})
                loc.click(timeout=BROWSER_TIMEOUT, no_wait_after=True)
                try:
                    page.wait_for_load_state("domcontentloaded", timeout=2000)
                except Exception:
                    pass
                if wait_seconds:
                    page.wait_for_timeout(int(wait_seconds * 1000))
                result = {"clicked": target_sel, "url": page.url, "title": page.title()}

            elif act == "type":
                import re as _re
                if not selector or text is None:
                    return json.dumps({"success": False, "result": None, "error": "Both selector and text required for type action"})
                if _re.search(r"pass(word|code)|\bpin\b|otp|cvv|card", selector, _re.I):
                    return json.dumps({"success": False, "result": None, "error": "Refused: cannot auto-fill password/PIN/OTP/card fields."})
                loc = None
                try:
                    css_loc = page.locator(selector)
                    if css_loc.count() > 0:
                        loc = css_loc.first
                except Exception:
                    loc = None
                if loc is None:
                    loc = _locate_input_semantic(page, selector)
                if loc is None:
                    return json.dumps({"success": False, "result": None, "error": f"Could not find field '{selector}'"})
                if (loc.get_attribute("type") or "").lower() == "password":
                    return json.dumps({"success": False, "result": None, "error": "Refused: password input detected."})
                loc.fill(text, timeout=BROWSER_TIMEOUT)
                if wait_seconds:
                    page.wait_for_timeout(int(wait_seconds * 1000))
                result = {"typed": text, "into": selector}

            elif act == "select":
                if not selector or text is None:
                    return json.dumps({"success": False, "result": None, "error": "Both selector and text (option value/label) required for select"})
                page.select_option(selector, text, timeout=BROWSER_TIMEOUT)
                result = {"selected": text, "in": selector}

            elif act == "check":
                if not selector:
                    return json.dumps({"success": False, "result": None, "error": "Selector required for check action"})
                page.check(selector, timeout=BROWSER_TIMEOUT)
                result = {"checked": selector}

            elif act == "press_key":
                if not text:
                    return json.dumps({"success": False, "result": None, "error": "Key name required in text for press_key"})
                if selector:
                    page.locator(selector).first.press(text, timeout=BROWSER_TIMEOUT)
                else:
                    page.keyboard.press(text)
                if wait_seconds:
                    page.wait_for_timeout(int(wait_seconds * 1000))
                result = {"pressed": text}

            elif act == "extract":
                if selector:
                    elements = page.query_selector_all(selector)
                    result = [el.inner_text() for el in elements[:50]]
                else:
                    result = page.inner_text("body")
                if not result:
                    result = "No content found"

            elif act == "screenshot":
                from nexus_config.settings import APP_ROOT
                temp_dir = APP_ROOT / "temp"
                temp_dir.mkdir(parents=True, exist_ok=True)
                out_path = temp_dir / f"browser_{int(time.time() * 1000)}.png"
                page.screenshot(path=str(out_path), full_page=True)
                result = {
                    "path": str(out_path),
                    "title": page.title(),
                    "url": page.url,
                    "text_preview": (page.inner_text("body") or "")[:2000],
                }

            elif act == "execute_js":
                if not javascript:
                    return json.dumps({"success": False, "result": None, "error": "JavaScript code required for execute_js action"})
                result = page.evaluate(javascript)

            elif act == "get_html":
                if selector:
                    el = page.query_selector(selector)
                    result = el.inner_html() if el else "Selector not found"
                else:
                    result = page.content()

            elif act == "wait":
                if wait_seconds:
                    page.wait_for_timeout(int(wait_seconds * 1000))
                result = f"Waited {wait_seconds}s"

            else:
                return json.dumps({
                    "success": False, "result": None,
                    "error": f"Unknown action: '{action}'. Valid: open, navigate, inspect, axtree, fill_form, click, type, select, check, press_key, upload_files, extract, screenshot, execute_js, get_html, wait, close, cdp_status, launch_debug_browser"
                })

            return json.dumps({
                "success": True,
                "result": result,
                "error": None,
            })

        return _SESSION.run(_exec_on_browser_thread)

    except ImportError:
        return json.dumps({
            "success": False, "result": None,
            "error": "Playwright not installed. Install with: pip install playwright && playwright install chromium"
        })
    except PwTimeout as e:
        return json.dumps({
            "success": False, "result": None,
            "error": f"Browser timeout: {e}"
        })
    except Exception as e:
        logger.error(f"browser_ghost error: {e}", exc_info=True)
        return json.dumps({
            "success": False, "result": None,
            "error": f"{type(e).__name__}: {e}"
        })