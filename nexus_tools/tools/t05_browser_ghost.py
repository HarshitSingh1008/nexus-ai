"""
NEXUS AI v4.0 — Tool 05: Playwright browser automation with Opera GX support.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides headless and headed browser automation via Playwright:
navigate, click, type, extract, screenshot, and execute JavaScript.
Supports Opera GX for user-visible automation.
"""

from concurrent.futures import ThreadPoolExecutor
import glob
import json
import logging
import os
import threading
import time
from typing import Optional, List, Dict, Any
from langchain_core.tools import tool

logger = logging.getLogger("nexus.tool.browser_ghost")

# ─── Constants ────────────────────────────────────────────────────────────────
BROWSER_TIMEOUT: int = 30000  # milliseconds

# Opera GX path (Windows)
OPERA_GX_PATH = os.path.expanduser(r"~\AppData\Local\Programs\Opera GX\opera.exe")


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

    def run(self, fn):
        """Execute fn on the dedicated Playwright thread."""
        with self._lock:
            return self._executor.submit(fn).result()

    def ensure_page(self, headless: bool = True, use_opera_gx: bool = False):
        from playwright.sync_api import sync_playwright

        # Relaunch if browser mode changed or page/browser was closed
        if self._page is not None:
            try:
                if (
                    not self._page.is_closed()
                    and self._headless == headless
                    and self._use_opera_gx == use_opera_gx
                ):
                    return self._page
            except Exception:
                pass
            self.close()

        try:
            self._pw = sync_playwright().start()
            executable_path = None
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
            ]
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
            self._headless = headless
            self._use_opera_gx = use_opera_gx
            return self._page
        except Exception:
            self.close()
            raise

    def close(self) -> None:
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


@tool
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
) -> str:
    """
    Control a persistent browser session to navigate, inspect forms, fill forms, click, and extract web content.
    
    Use this tool when: The user needs to interact with a web page, fill out web forms,
    click buttons, run JavaScript, or extract content across multiple steps.
    The session stays open across calls until action="close".
    
    Args:
        action: One of: "open", "navigate", "inspect", "fill_form", "click", "type",
                "select", "check", "press_key", "extract", "screenshot", "execute_js",
                "get_html", "wait", "close"
        url: Target URL (required for "open" / "navigate" actions).
        selector: CSS selector for element targeting.
        text: Text to type, option value for "select", key name for "press_key", or JSON dict for "fill_form".
        javascript: JavaScript code to execute (for "execute_js" action).
        fields: Dict mapping CSS selectors to values for "fill_form" action.
        headless: Run browser in headless mode (defaults to False for "open").
        wait_seconds: Seconds to wait after action before returning.
        use_opera_gx: If True, launches Opera GX browser (requires headed mode).
    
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
        if act == "close":
            _SESSION.run(lambda: _SESSION.close())
            return json.dumps({"success": True, "result": "Browser closed", "error": None})

        # "open" defaults to visible browser unless caller explicitly passed headless
        effective_headless = False if (act == "open" and headless is True and not use_opera_gx) else headless
        if use_opera_gx:
            effective_headless = False

        def _exec_on_browser_thread():
            page = _SESSION.ensure_page(headless=effective_headless, use_opera_gx=use_opera_gx)
            result: Any = None

            if act in ("navigate", "open"):
                if not url:
                    return json.dumps({"success": False, "result": None, "error": "URL required for navigate/open action"})
                page.goto(url, wait_until="domcontentloaded", timeout=BROWSER_TIMEOUT)
                try:
                    page.wait_for_load_state("networkidle", timeout=1500)
                except Exception:
                    pass
                if wait_seconds:
                    page.wait_for_timeout(int(wait_seconds * 1000))
                result = {"title": page.title(), "url": page.url}

            elif act == "inspect":
                result = page.evaluate(_INSPECT_JS)

            elif act == "fill_form":
                field_map = fields
                if field_map is None and text:
                    field_map = json.loads(text)
                if not isinstance(field_map, dict) or not field_map:
                    return json.dumps({"success": False, "result": None, "error": "fields dict required for fill_form action"})
                filled = []
                for sel, val in field_map.items():
                    el = page.locator(sel).first
                    tag = el.evaluate("e => e.tagName.toLowerCase()")
                    etype = (el.get_attribute("type") or "").lower()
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
                if not selector:
                    return json.dumps({"success": False, "result": None, "error": "Selector required for click action"})
                page.locator(selector).first.click(timeout=BROWSER_TIMEOUT, no_wait_after=True)
                try:
                    page.wait_for_load_state("domcontentloaded", timeout=2000)
                except Exception:
                    pass
                if wait_seconds:
                    page.wait_for_timeout(int(wait_seconds * 1000))
                result = {"clicked": selector, "url": page.url, "title": page.title()}

            elif act == "type":
                if not selector or text is None:
                    return json.dumps({"success": False, "result": None, "error": "Both selector and text required for type action"})
                page.fill(selector, text, timeout=BROWSER_TIMEOUT)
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
                    "error": f"Unknown action: '{action}'. Valid: open, navigate, inspect, fill_form, click, type, select, check, press_key, extract, screenshot, execute_js, get_html, wait, close"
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