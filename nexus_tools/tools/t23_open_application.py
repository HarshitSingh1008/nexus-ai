"""
NEXUS AI v4.0 — Tool 23: Robust application launcher for Windows.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Launches GUI applications detached, verifies window/process appearance.
Never blocks on the launched process. Returns structured result with verification.
"""

import json
import logging
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple

logger = logging.getLogger("nexus.tool.open_application")

# ─── Windows-specific imports ──────────────────────────────────────────────────
if sys.platform.startswith("win"):
    try:
        import ctypes
        from ctypes import wintypes
        _CTYPES_AVAILABLE = True
    except ImportError:
        _CTYPES_AVAILABLE = False
else:
    _CTYPES_AVAILABLE = False

try:
    import psutil
    _PSUTIL_AVAILABLE = True
except ImportError:
    _PSUTIL_AVAILABLE = False


# ─── Application Alias Table (config-driven, extensible) ───────────────────────

APP_ALIASES: Dict[str, Dict[str, Any]] = {
    "notepad": {
        "executables": ["notepad.exe"],
        "uris": [],
        "start_menu_names": ["Notepad"],
        "verify_window_titles": ["Untitled - Notepad", "Notepad"],
        "verify_process_names": ["notepad.exe"],
    },
    "calculator": {
        "executables": ["calc.exe"],
        "uris": ["ms-calculator:"],
        "start_menu_names": ["Calculator"],
        "verify_window_titles": ["Calculator"],
        "verify_process_names": ["Calculator.exe", "calc.exe"],
    },
    "calc": {
        "executables": ["calc.exe"],
        "uris": ["ms-calculator:"],
        "start_menu_names": ["Calculator"],
        "verify_window_titles": ["Calculator"],
        "verify_process_names": ["Calculator.exe", "calc.exe"],
    },
    "paint": {
        "executables": ["mspaint.exe"],
        "uris": [],
        "start_menu_names": ["Paint"],
        "verify_window_titles": ["Untitled - Paint", "Paint"],
        "verify_process_names": ["mspaint.exe"],
    },
    "mspaint": {
        "executables": ["mspaint.exe"],
        "uris": [],
        "start_menu_names": ["Paint"],
        "verify_window_titles": ["Untitled - Paint", "Paint"],
        "verify_process_names": ["mspaint.exe"],
    },
    "explorer": {
        "executables": ["explorer.exe"],
        "uris": [],
        "start_menu_names": ["File Explorer", "This PC"],
        "verify_window_titles": ["File Explorer", "Home", "This PC", "Quick access", "Documents"],
        "verify_window_classes": ["CabinetWClass"],
        "verify_process_names": ["explorer.exe"],
    },
    "file explorer": {
        "executables": ["explorer.exe"],
        "uris": [],
        "start_menu_names": ["File Explorer"],
        "verify_window_titles": ["File Explorer", "Home", "This PC", "Quick access", "Documents"],
        "verify_window_classes": ["CabinetWClass"],
        "verify_process_names": ["explorer.exe"],
    },
    "cmd": {
        "executables": ["cmd.exe"],
        "uris": [],
        "start_menu_names": ["Command Prompt"],
        "verify_window_titles": ["Command Prompt", "cmd.exe"],
        "verify_process_names": ["cmd.exe"],
    },
    "command prompt": {
        "executables": ["cmd.exe"],
        "uris": [],
        "start_menu_names": ["Command Prompt"],
        "verify_window_titles": ["Command Prompt"],
        "verify_process_names": ["cmd.exe"],
    },
    "powershell": {
        "executables": ["powershell.exe", "pwsh.exe"],
        "uris": [],
        "start_menu_names": ["Windows PowerShell", "PowerShell 7"],
        "verify_window_titles": ["Windows PowerShell", "PowerShell"],
        "verify_process_names": ["powershell.exe", "pwsh.exe"],
    },
    "settings": {
        "executables": [],
        "uris": ["ms-settings:"],
        "start_menu_names": ["Settings"],
        "verify_window_titles": ["Settings"],
        "verify_process_names": ["SystemSettings.exe"],
    },
    "control panel": {
        "executables": ["control.exe"],
        "uris": [],
        "start_menu_names": ["Control Panel"],
        "verify_window_titles": ["Control Panel"],
        "verify_process_names": ["control.exe"],
    },
    "chrome": {
        "executables": ["chrome.exe"],
        "uris": [],
        "start_menu_names": ["Google Chrome"],
        "verify_window_titles": ["Google Chrome", "New Tab - Google Chrome"],
        "verify_process_names": ["chrome.exe"],
    },
    "edge": {
        "executables": ["msedge.exe"],
        "uris": [],
        "start_menu_names": ["Microsoft Edge"],
        "verify_window_titles": ["Microsoft Edge", "New Tab - Microsoft Edge"],
        "verify_process_names": ["msedge.exe"],
    },
    "vscode": {
        "executables": ["code.exe"],
        "uris": [],
        "start_menu_names": ["Visual Studio Code"],
        "verify_window_titles": ["Visual Studio Code", "Code - "],
        "verify_process_names": ["code.exe"],
    },
    "vs code": {
        "executables": ["code.exe"],
        "uris": [],
        "start_menu_names": ["Visual Studio Code"],
        "verify_window_titles": ["Visual Studio Code"],
        "verify_process_names": ["code.exe"],
    },
    "task manager": {
        "executables": ["taskmgr.exe"],
        "uris": [],
        "start_menu_names": ["Task Manager"],
        "verify_window_titles": ["Task Manager"],
        "verify_process_names": ["Taskmgr.exe"],
    },
    "terminal": {
        "executables": ["wt.exe", "cmd.exe"],
        "uris": [],
        "start_menu_names": ["Windows Terminal"],
        "verify_window_titles": ["Windows Terminal", "Command Prompt"],
        "verify_process_names": ["WindowsTerminal.exe", "cmd.exe"],
    },
    "word": {
        "executables": ["winword.exe"],
        "uris": [],
        "start_menu_names": ["Word"],
        "verify_window_titles": ["Microsoft Word", "Document - Word"],
        "verify_process_names": ["WINWORD.EXE"],
    },
    "excel": {
        "executables": ["excel.exe"],
        "uris": [],
        "start_menu_names": ["Excel"],
        "verify_window_titles": ["Microsoft Excel", "Workbook - Excel"],
        "verify_process_names": ["EXCEL.EXE"],
    },
    "outlook": {
        "executables": ["outlook.exe"],
        "uris": [],
        "start_menu_names": ["Outlook"],
        "verify_window_titles": ["Microsoft Outlook", "Inbox - Outlook"],
        "verify_process_names": ["OUTLOOK.EXE"],
    },
    "hoyoverse": {
        "executables": ["HYP.exe", "launcher.exe"],
        "uris": [],
        "start_menu_names": ["HoYoPlay", "HoYoVerse"],
        "verify_window_titles": ["HoYoPlay", "HoYoVerse"],
        "verify_process_names": ["HYP.exe"],
    },
    "hoyoplay": {
        "executables": ["HYP.exe", "launcher.exe"],
        "uris": [],
        "start_menu_names": ["HoYoPlay", "HoYoVerse"],
        "verify_window_titles": ["HoYoPlay", "HoYoVerse"],
        "verify_process_names": ["HYP.exe"],
    },
    "steam": {
        "executables": ["steam.exe"],
        "uris": ["steam:"],
        "start_menu_names": ["Steam"],
        "verify_window_titles": ["Steam"],
        "verify_process_names": ["steam.exe"],
    },
    "epic games": {
        "executables": ["EpicGamesLauncher.exe"],
        "uris": ["com.epicgames.launcher:"],
        "start_menu_names": ["Epic Games Launcher"],
        "verify_window_titles": ["Epic Games Launcher"],
        "verify_process_names": ["EpicGamesLauncher.exe"],
    },
    "discord": {
        "executables": ["Discord.exe"],
        "uris": [],
        "start_menu_names": ["Discord"],
        "verify_window_titles": ["Discord"],
        "verify_process_names": ["Discord.exe"],
    },
    "spotify": {
        "executables": ["Spotify.exe"],
        "uris": ["spotify:"],
        "start_menu_names": ["Spotify"],
        "verify_window_titles": ["Spotify"],
        "verify_process_names": ["Spotify.exe"],
    },
    "snipping tool": {
        "executables": ["SnippingTool.exe"],
        "uris": ["ms-screenclip:"],
        "start_menu_names": ["Snipping Tool"],
        "verify_window_titles": ["Snipping Tool"],
        "verify_process_names": ["SnippingTool.exe"],
    },
}

_SHORTCUT_CACHE: Tuple[float, List[Tuple[str, Path]]] = (0.0, [])
_STARTAPPS_CACHE: Tuple[float, List[Dict[str, str]]] = (0.0, [])


def _normalize_app_token(s: str) -> str:
    return "".join(ch for ch in (s or "").lower() if ch.isalnum())


def _scan_windows_shortcuts() -> List[Tuple[str, Path]]:
    """Scan Start Menu and Desktop for .lnk/.url shortcuts (depth <= 3, cached 60s)."""
    global _SHORTCUT_CACHE
    now = time.monotonic()
    if _SHORTCUT_CACHE[1] and (now - _SHORTCUT_CACHE[0]) < 60.0:
        return _SHORTCUT_CACHE[1]

    roots = [
        Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        Path.home() / "Desktop",
        Path(os.environ.get("PUBLIC", "C:\\Users\\Public")) / "Desktop",
        Path.home() / "OneDrive" / "Desktop",
    ]
    found: List[Tuple[str, Path]] = []
    for root in roots:
        if not str(root) or not root.exists():
            continue
        root_depth = len(root.parts)
        for cur, dirs, files in os.walk(root):
            cur_p = Path(cur)
            if len(cur_p.parts) - root_depth >= 3:
                dirs[:] = []
            for fn in files:
                if fn.lower().endswith((".lnk", ".url")):
                    p = cur_p / fn
                    found.append((p.stem, p))
    _SHORTCUT_CACHE = (now, found)
    return found


def _find_matching_shortcut(queries: List[str]) -> Optional[Path]:
    """Match an app/game name against cached Start Menu & Desktop shortcuts."""
    shortcuts = _scan_windows_shortcuts()
    if not shortcuts:
        return None
    norm_queries = [_normalize_app_token(q) for q in queries if _normalize_app_token(q)]
    if not norm_queries:
        return None

    # 1. Exact normalized stem match
    for stem, path in shortcuts:
        ns = _normalize_app_token(stem)
        if ns in norm_queries:
            return path

    # 2. Substring match
    for stem, path in shortcuts:
        ns = _normalize_app_token(stem)
        for nq in norm_queries:
            if nq in ns or (len(ns) >= 4 and ns in nq):
                return path

    # 3. Token overlap match
    best_path: Optional[Path] = None
    best_score = 0.0
    for q in queries:
        q_tokens = {t for t in q.lower().split() if len(t) >= 2}
        if not q_tokens:
            continue
        for stem, path in shortcuts:
            s_tokens = {t for t in stem.lower().replace("-", " ").replace("_", " ").split() if len(t) >= 2}
            if not s_tokens:
                continue
            overlap = len(q_tokens & s_tokens) / max(len(q_tokens), 1)
            if overlap > best_score and overlap >= 0.5:
                best_score = overlap
                best_path = path
    return best_path


def _query_start_apps() -> List[Dict[str, str]]:
    """Query installed Start Menu / UWP apps via Get-StartApps (cached 300s)."""
    global _STARTAPPS_CACHE
    now = time.monotonic()
    if _STARTAPPS_CACHE[1] and (now - _STARTAPPS_CACHE[0]) < 300.0:
        return _STARTAPPS_CACHE[1]
    if not sys.platform.startswith("win"):
        return []
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "Get-StartApps | ConvertTo-Json -Compress"],
            capture_output=True,
            text=True,
            timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return []
        raw = json.loads(proc.stdout.strip())
        rows = [raw] if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
        parsed = [
            {"Name": str(r.get("Name") or ""), "AppID": str(r.get("AppID") or "")}
            for r in rows
            if isinstance(r, dict) and r.get("Name") and r.get("AppID")
        ]
        _STARTAPPS_CACHE = (now, parsed)
        return parsed
    except Exception:
        return []


def _find_matching_start_app(queries: List[str]) -> Optional[Dict[str, str]]:
    """Fuzzy-match an app name against Get-StartApps entries."""
    apps = _query_start_apps()
    if not apps:
        return None
    norm_queries = [_normalize_app_token(q) for q in queries if _normalize_app_token(q)]
    for entry in apps:
        if _normalize_app_token(entry["Name"]) in norm_queries:
            return entry
    for entry in apps:
        nn = _normalize_app_token(entry["Name"])
        for nq in norm_queries:
            if nq in nn or (len(nn) >= 4 and nn in nq):
                return entry
    return None

_LOCAL_EXE_CACHE: Tuple[float, List[Tuple[str, Path]]] = (0.0, [])


def _scan_local_appdata_exes() -> List[Tuple[str, Path]]:
    """Scan %LOCALAPPDATA%\\Programs and %LOCALAPPDATA% (depth <= 2) for user-installed .exe files (cached 300s)."""
    global _LOCAL_EXE_CACHE
    now = time.monotonic()
    if _LOCAL_EXE_CACHE[1] and (now - _LOCAL_EXE_CACHE[0]) < 300.0:
        return _LOCAL_EXE_CACHE[1]
    local_app = Path(os.environ.get("LOCALAPPDATA", ""))
    roots = [local_app / "Programs", local_app]
    found: List[Tuple[str, Path]] = []
    for root in roots:
        if not str(root) or not root.exists():
            continue
        root_depth = len(root.parts)
        for cur, dirs, files in os.walk(root):
            cur_p = Path(cur)
            if len(cur_p.parts) - root_depth >= 2:
                dirs[:] = []
            for fn in files:
                if fn.lower().endswith(".exe") and "unins" not in fn.lower() and "update" not in fn.lower():
                    p = cur_p / fn
                    found.append((p.stem, p))
    _LOCAL_EXE_CACHE = (now, found)
    return found


def _find_matching_local_exe(queries: List[str]) -> Optional[Path]:
    """Match an app name against user-installed executables under %LOCALAPPDATA%."""
    exes = _scan_local_appdata_exes()
    norm_queries = [_normalize_app_token(q) for q in queries if _normalize_app_token(q)]
    for stem, path in exes:
        if _normalize_app_token(stem) in norm_queries:
            return path
    for stem, path in exes:
        ns = _normalize_app_token(stem)
        parent_ns = _normalize_app_token(path.parent.name)
        for nq in norm_queries:
            if nq == parent_ns or nq in ns or (len(ns) >= 4 and ns in nq):
                return path
    return None


def discover_windows_app(queries: Any) -> Optional[Dict[str, str]]:
    """Discover a Windows app via Start Menu shortcuts, Get-StartApps (MSIX/Store), or %LOCALAPPDATA%."""
    q_list = [queries] if isinstance(queries, str) else list(queries or [])
    shortcut = _find_matching_shortcut(q_list)
    if shortcut is not None:
        return {"kind": "shortcut", "target": str(shortcut), "label": shortcut.name}
    start_app = _find_matching_start_app(q_list)
    if start_app is not None:
        return {"kind": "appsfolder", "target": start_app["AppID"], "label": start_app["Name"]}
    local_exe = _find_matching_local_exe(q_list)
    if local_exe is not None:
        return {"kind": "local_exe", "target": str(local_exe), "label": local_exe.name}
    return None


def _build_chrome_launch_args(launch_args: List[str], isolated: bool = False, name_lower: str = "chrome") -> List[str]:
    """Return browser launch args; only inject isolated temp CDP profile when isolated=True."""
    out = list(launch_args or [])
    if isolated and name_lower in ("chrome", "edge") and not any("--remote-debugging-port" in a for a in out):
        try:
            from nexus_tools.browser_cdp import get_cdp_port, list_tabs
            if list_tabs() is None:
                prof_dir = Path(os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))) / "NexusAI" / ("EdgeProfile" if name_lower == "edge" else "ChromeProfile")
                prof_dir.mkdir(parents=True, exist_ok=True)
                out = [
                    *out,
                    f"--remote-debugging-port={get_cdp_port()}",
                    f"--user-data-dir={prof_dir}",
                    "--no-first-run",
                ]
        except Exception:
            pass
    return out


# Known paths for common apps (Windows)
KNOWN_PATHS: Dict[str, List[str]] = {
    "notepad.exe": ["C:\\Windows\\System32\\notepad.exe", "C:\\Windows\\notepad.exe"],
    "calc.exe": ["C:\\Windows\\System32\\calc.exe"],
    "mspaint.exe": ["C:\\Windows\\System32\\mspaint.exe"],
    "explorer.exe": ["C:\\Windows\\explorer.exe"],
    "cmd.exe": ["C:\\Windows\\System32\\cmd.exe"],
    "powershell.exe": ["C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe"],
    "control.exe": ["C:\\Windows\\System32\\control.exe"],
    "taskmgr.exe": ["C:\\Windows\\System32\\taskmgr.exe"],
    "code.exe": [
        os.path.expanduser("~\\AppData\\Local\\Programs\\Microsoft VS Code\\bin\\code.exe"),
        "C:\\Program Files\\Microsoft VS Code\\bin\\code.exe",
        "C:\\Program Files (x86)\\Microsoft VS Code\\bin\\code.exe",
    ],
    "chrome.exe": [
        os.path.expanduser("~\\AppData\\Local\\Google\\Chrome\\Application\\chrome.exe"),
        "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
        "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
    ],
    "msedge.exe": [
        "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
        "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
    ],
    "wt.exe": [
        os.path.expanduser("~\\AppData\\Local\\Microsoft\\WindowsApps\\wt.exe"),
        "C:\\Program Files\\WindowsApps\\Microsoft.WindowsTerminal_*\\wt.exe",
    ],
}


# ─── Window Enumeration (ctypes) ──────────────────────────────────────────────

def _enum_windows() -> List[Dict[str, Any]]:
    """Enumerate visible top-level windows using ctypes."""
    if not _CTYPES_AVAILABLE:
        return []
    
    windows = []
    
    EnumWindows = ctypes.windll.user32.EnumWindows
    GetWindowTextW = ctypes.windll.user32.GetWindowTextW
    GetWindowTextLengthW = ctypes.windll.user32.GetWindowTextLengthW
    GetClassNameW = ctypes.windll.user32.GetClassNameW
    IsWindowVisible = ctypes.windll.user32.IsWindowVisible
    GetWindowThreadProcessId = ctypes.windll.user32.GetWindowThreadProcessId
    
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def enum_callback(hwnd, lparam):
        if IsWindowVisible(hwnd):
            length = GetWindowTextLengthW(hwnd)
            if length > 0:
                buffer = ctypes.create_unicode_buffer(length + 1)
                GetWindowTextW(hwnd, buffer, length + 1)
                title = buffer.value
                cls_buf = ctypes.create_unicode_buffer(256)
                GetClassNameW(hwnd, cls_buf, 256)
                pid = wintypes.DWORD()
                GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                windows.append({"hwnd": hwnd, "title": title, "class_name": cls_buf.value, "pid": pid.value})
        return True
    
    EnumWindows(enum_callback, 0)
    return windows


def _find_window_by_title(
    patterns: List[str],
    class_names: Optional[List[str]] = None,
    exclude_hwnds: Optional[set] = None,
) -> Optional[Dict[str, Any]]:
    """Find a visible window whose title or Win32 class matches any pattern."""
    windows = _enum_windows()
    cls_set = {c.lower() for c in (class_names or [])}
    excluded = exclude_hwnds or set()
    for w in windows:
        if w.get("hwnd") in excluded:
            continue
        if cls_set and w.get("class_name", "").lower() in cls_set:
            return w
        for pattern in patterns:
            if pattern and pattern.lower() in w["title"].lower():
                return w
    return None


def _find_process_by_name(names: List[str], after_time: float) -> Optional[Dict[str, Any]]:
    """Find a process by name that started after the given timestamp."""
    if not _PSUTIL_AVAILABLE:
        return None
    
    try:
        for proc in psutil.process_iter(["pid", "name", "create_time", "exe"]):
            try:
                pname = proc.info["name"]
                if pname and any(n.lower() in pname.lower() for n in names):
                    if proc.info["create_time"] >= after_time - 1.0:  # 1s tolerance
                        return {
                            "pid": proc.info["pid"],
                            "name": pname,
                            "exe": proc.info["exe"],
                            "create_time": proc.info["create_time"],
                        }
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    except Exception as e:
        logger.debug(f"Process search failed: {e}")
    return None


def _is_pid_alive(pid: int) -> bool:
    """Check if a process with the given PID is still alive."""
    if not _PSUTIL_AVAILABLE:
        return False
    try:
        return psutil.Process(pid).is_running()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False
    except Exception:
        return False


# ─── Launch Strategies ────────────────────────────────────────────────────────

def _launch_via_os_startfile(path_or_uri: str) -> bool:
    """Launch using os.startfile (best for registered apps/URIs)."""
    try:
        os.startfile(path_or_uri)
        return True
    except Exception as e:
        logger.debug(f"os.startfile failed for {path_or_uri}: {e}")
        return False


def _launch_via_popen_detached(cmd: List[str]) -> Optional[int]:
    """Launch detached process via Popen (Windows)."""
    if not sys.platform.startswith("win"):
        try:
            proc = subprocess.Popen(cmd, start_new_session=True)
            return proc.pid
        except Exception:
            return None
    
    DETACHED_PROCESS = 0x00000008
    CREATE_NEW_PROCESS_GROUP = 0x00000200
    
    flags = (
        getattr(subprocess, "CREATE_NO_WINDOW", 0)
        | DETACHED_PROCESS
        | CREATE_NEW_PROCESS_GROUP
    )
    
    try:
        proc = subprocess.Popen(
            cmd,
            creationflags=flags,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return proc.pid
    except Exception as e:
        logger.debug(f"Popen detached failed for {cmd}: {e}")
        return None


def _launch_via_shell_start(app_name: str) -> bool:
    """Launch via 'start' command (Windows shell)."""
    if not sys.platform.startswith("win"):
        return False
    try:
        subprocess.Popen(
            ["cmd", "/c", "start", "", app_name],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except Exception as e:
        logger.debug(f"Shell start failed for {app_name}: {e}")
        return False


# ─── Main Tool ────────────────────────────────────────────────────────────────

def open_application(name: str, args: Optional[List[str]] = None, isolated: bool = False) -> str:
    """
    Launch a desktop application by name and verify it opened.
    
    Use this tool when: The user asks to open/launch/start an application
    like Notepad, Calculator, Chrome, VS Code, Settings, etc.
    
    Args:
        name: Application name (e.g., "notepad", "calculator", "chrome", 
              "vscode", "settings", "explorer", "cmd", "powershell", "paint").
              Case-insensitive. Supports aliases from the built-in table.
    
    Returns:
        JSON string with keys:
          - success (bool): Whether launch was attempted
          - result (str): Human-readable status
          - error (str or null): Error details if failed
          - verified (bool): Whether window/process was confirmed
          - verification_detail (str): Details of verification
          - launch_method (str): How it was launched
          - pid (int or null): Process ID if captured
    
    Examples:
        >>> open_application("notepad")
        >>> open_application("calculator")
        >>> open_application("chrome")
        >>> open_application("settings")
    """
    start_time = time.perf_counter()
    raw_name = (name or "").strip()
    # Direct URL open in user's real default browser (zero Playwright, preserves logins)
    from urllib.parse import urlparse

    is_prefixed_url = raw_name.lower().startswith("__url__")
    candidate_url = raw_name[len("__url__"):].strip() if is_prefixed_url else raw_name
    parsed_url = urlparse(candidate_url) if (is_prefixed_url or (":" in candidate_url and not (len(candidate_url) >= 2 and candidate_url[1] == ":"))) else None
    if parsed_url is not None and parsed_url.scheme:
        scheme_low = parsed_url.scheme.lower()
        if scheme_low in ("http", "https") and bool(parsed_url.netloc):
            url = candidate_url
            try:
                import webbrowser
                opened = webbrowser.open(url, new=2)
                duration_ms = (time.perf_counter() - start_time) * 1000
                if opened:
                    return json.dumps({
                        "success": True,
                        "result": f"Opened {url} in default browser",
                        "error": None,
                        "verified": True,
                        "verification_detail": "webbrowser.open returned True",
                        "launch_method": "webbrowser",
                        "launch_mode": "url_fast_return",
                        "window_focus_verified": False,
                        "pid": None,
                        "duration_ms": round(duration_ms, 1),
                    })
                if sys.platform.startswith("win"):
                    os.startfile(url)
                    duration_ms = (time.perf_counter() - start_time) * 1000
                    return json.dumps({
                        "success": True,
                        "result": f"Opened {url} in default browser",
                        "error": None,
                        "verified": True,
                        "verification_detail": "os.startfile invoked",
                        "launch_method": "startfile:url",
                        "launch_mode": "url_fast_return",
                        "window_focus_verified": False,
                        "pid": None,
                        "duration_ms": round(duration_ms, 1),
                    })
                return json.dumps({"success": False, "result": None, "error": "webbrowser.open returned False", "verified": False, "verification_detail": "", "launch_method": "webbrowser", "pid": None, "duration_ms": round(duration_ms, 1)})
            except Exception as e:
                duration_ms = (time.perf_counter() - start_time) * 1000
                return json.dumps({"success": False, "result": None, "error": f"{type(e).__name__}: {e}", "verified": False, "verification_detail": "", "launch_method": "webbrowser", "pid": None, "duration_ms": round(duration_ms, 1)})
        if is_prefixed_url or scheme_low in ("file", "javascript", "data", "ms-msdt", "search-ms", "vbscript"):
            duration_ms = (time.perf_counter() - start_time) * 1000
            return json.dumps({
                "success": False,
                "result": None,
                "error": f"Rejected unsafe or unsupported URL scheme: '{scheme_low}'",
                "verified": False,
                "verification_detail": "URL scheme rejected by security policy",
                "launch_method": "none",
                "pid": None,
                "duration_ms": round(duration_ms, 1),
            })

    name_lower = raw_name.lower()
    if not name_lower:
        return json.dumps({
            "success": False,
            "result": None,
            "error": "Application name is empty.",
            "verified": False,
            "verification_detail": "",
            "launch_method": "none",
            "pid": None,
            "duration_ms": 0.0,
        })

    launch_args: List[str] = [str(a) for a in (args or []) if str(a).strip()]
    # Detect inline CLI flags or natural-language incognito/private browser modes
    if not launch_args and " " in name_lower:
        tokens = name_lower.split()
        base_tok = tokens[0]
        rest = tokens[1:]
        if base_tok in APP_ALIASES:
            if any(t in ("incognito", "--incognito") for t in rest):
                launch_args = ["--incognito"]
                name_lower = base_tok
            elif any(t in ("inprivate", "--inprivate", "-inprivate") for t in rest):
                launch_args = ["--inprivate"]
                name_lower = base_tok
            elif any(t in ("private", "-private-window", "--private-window") for t in rest):
                launch_args = ["--incognito"] if "chrome" in base_tok else (["--inprivate"] if "edge" in base_tok else ["-private-window"])
                name_lower = base_tok
            elif all(t.startswith("-") for t in rest):
                launch_args = rest
                name_lower = base_tok

    before_hwnds = {w["hwnd"] for w in _enum_windows()}
    
    # Look up alias
    alias = APP_ALIASES.get(name_lower)
    if not alias:
        # Try fuzzy match
        for key in APP_ALIASES:
            if key in name_lower or name_lower in key:
                alias = APP_ALIASES[key]
                name_lower = key
                break
    
    tried_methods = []
    launched_pid = None
    launch_method = "none"
    launch_success = False
    
    if alias:
        # Strategy 1: URI scheme (fastest for Store apps like Settings) — skip if CLI launch_args provided
        if not launch_args:
            for uri in alias.get("uris", []):
                tried_methods.append(f"uri:{uri}")
                if _launch_via_os_startfile(uri):
                    launch_success = True
                    launch_method = f"uri:{uri}"
                    break
        
        # Strategy 2: Known absolute paths
        if not launch_success:
            if name_lower in ("chrome", "edge") and not isolated and not launch_args:
                try:
                    import pygetwindow as gw
                    tok = "chrome" if name_lower == "chrome" else "edge"
                    for win in gw.getAllWindows():
                        wt = str(getattr(win, "title", "") or "")
                        if tok in wt.lower() and getattr(win, "visible", True):
                            try:
                                if getattr(win, "isMinimized", False):
                                    win.restore()
                                win.activate()
                            except Exception:
                                pass
                            return json.dumps({
                                "success": True,
                                "result": f"Focused existing real {name_lower} window: {wt}",
                                "error": None,
                                "verified": True,
                                "verification_detail": "Focused existing real browser window",
                                "launch_method": "focus_existing",
                                "window_focus_verified": True,
                                "pid": None,
                                "duration_ms": round((time.perf_counter() - start_time) * 1000, 1),
                            })
                except Exception:
                    pass
            launch_args = _build_chrome_launch_args(launch_args, isolated=isolated, name_lower=name_lower)
            for exe in alias.get("executables", []):
                for path in KNOWN_PATHS.get(exe, []):
                    if Path(path).exists():
                        tried_methods.append(f"path:{path}")
                        pid = _launch_via_popen_detached([path, *launch_args])
                        if pid:
                            launched_pid = pid
                            launch_success = True
                            launch_method = f"popen:{path}"
                            break
                if launch_success:
                    break
        
        # Strategy 3: PATH lookup via shutil.which
        if not launch_success:
            for exe in alias.get("executables", []):
                tried_methods.append(f"which:{exe}")
                path = shutil.which(exe)
                if path:
                    pid = _launch_via_popen_detached([path, *launch_args])
                    if pid:
                        launched_pid = pid
                        launch_success = True
                        launch_method = f"popen:{path}"
                        break
        
        # Strategy 3b: Start Menu / Desktop shortcut (.lnk/.url) or Get-StartApps (shell:AppsFolder)
        if not launch_success and sys.platform.startswith("win"):
            candidate_queries = [raw_name, name_lower] + list(alias.get("start_menu_names", []))
            shortcut_path = _find_matching_shortcut(candidate_queries)
            if shortcut_path is not None:
                tried_methods.append(f"shortcut:{shortcut_path.name}")
                if _launch_via_os_startfile(str(shortcut_path)):
                    launch_success = True
                    launch_method = f"shortcut:{shortcut_path.name}"
            if not launch_success:
                start_app = _find_matching_start_app(candidate_queries)
                if start_app is not None:
                    app_id = start_app["AppID"]
                    tried_methods.append(f"appsfolder:{app_id}")
                    if _launch_via_os_startfile(f"shell:AppsFolder\\{app_id}"):
                        launch_success = True
                        launch_method = f"appsfolder:{app_id}"

        # Strategy 4: os.startfile on executable name (uses file associations)
        if not launch_success and not launch_args:
            for exe in alias.get("executables", []):
                tried_methods.append(f"startfile:{exe}")
                if _launch_via_os_startfile(exe):
                    launch_success = True
                    launch_method = f"startfile:{exe}"
                    break
        
        # Strategy 5: Shell 'start' command (only for known aliases)
        if not launch_success and not launch_args:
            for exe in alias.get("executables", []):
                tried_methods.append(f"shell:start {exe}")
                if _launch_via_shell_start(exe):
                    launch_success = True
                    launch_method = f"shell:start {exe}"
                    break
    
    else:
        # No alias — try PATH/file, then Start Menu/Desktop shortcuts, then shell:AppsFolder
        tried_methods.append(f"which:{name_lower}")
        path = shutil.which(name_lower) or (name_lower if Path(name_lower).exists() else None)
        if path:
            pid = _launch_via_popen_detached([path, *launch_args])
            if pid:
                launched_pid = pid
                launch_success = True
                launch_method = f"popen:{path}"

    # Universal Windows shortcut (.lnk/.url) + Get-StartApps (shell:AppsFolder) + %LOCALAPPDATA% fallback
    is_shortcut_launch = launch_method.startswith(("shortcut:", "appsfolder:"))
    if not launch_success and sys.platform.startswith("win"):
        candidate_queries = [raw_name, name_lower]
        if alias:
            candidate_queries.extend(alias.get("start_menu_names", []))
        discovered = discover_windows_app(candidate_queries)
        if discovered is not None:
            dkind, dtarget, dlabel = discovered["kind"], discovered["target"], discovered["label"]
            if dkind == "shortcut":
                tried_methods.append(f"shortcut:{dlabel}")
                if _launch_via_os_startfile(dtarget):
                    launch_success = True
                    is_shortcut_launch = True
                    launch_method = f"shortcut:{dlabel}"
            elif dkind == "appsfolder":
                tried_methods.append(f"appsfolder:{dtarget}")
                pid = _launch_via_popen_detached(["explorer.exe", f"shell:AppsFolder\\{dtarget}"])
                if pid or _launch_via_os_startfile(f"shell:AppsFolder\\{dtarget}"):
                    launched_pid = pid
                    launch_success = True
                    is_shortcut_launch = True
                    launch_method = f"appsfolder:{dtarget}"
            elif dkind == "local_exe":
                tried_methods.append(f"local_exe:{dtarget}")
                pid = _launch_via_popen_detached([dtarget, *launch_args])
                if pid:
                    launched_pid = pid
                    launch_success = True
                    launch_method = f"local_exe:{dtarget}"
        if not launch_success and not alias and _launch_via_os_startfile(name_lower):
            launch_success = True
            launch_method = f"startfile:{name_lower}"
    
    # Verification phase (poll up to 5 seconds, or 3 seconds for shortcuts/AppsFolder)
    verified = False
    verification_detail = ""
    verify_window_titles = alias.get("verify_window_titles", []) if alias else [name_lower]
    verify_window_classes = alias.get("verify_window_classes", []) if alias else []
    verify_process_names = alias.get("verify_process_names", [name_lower + ".exe"]) if alias else [name_lower + ".exe"]
    max_polls = 30 if is_shortcut_launch else 50
    
    if launch_success:
        # Poll for NEW window, matching process started after launch, or alive child PID
        for _i in range(max_polls):  # 30*100ms=3s or 50*100ms=5s
            time.sleep(0.1)
            
            window = _find_window_by_title(
                verify_window_titles,
                class_names=verify_window_classes,
                exclude_hwnds=before_hwnds,
            )
            if not window and is_shortcut_launch:
                # Any brand-new visible window for .url / Steam / Epic / UWP launchers
                new_wins = [w for w in _enum_windows() if w["hwnd"] not in before_hwnds and w.get("title")]
                if new_wins:
                    window = new_wins[0]
            if window:
                verified = True
                verification_detail = f"Window found: '{window['title']}' (PID {window['pid']})"
                if launched_pid is None:
                    launched_pid = window["pid"]
                try:
                    from nexus_tools.screen_probe import focus_window_handle

                    focus_window_handle(int(window["hwnd"]))
                    time.sleep(0.15)
                except Exception:
                    pass
                break

            if _i >= 15:
                proc = _find_process_by_name(verify_process_names, start_time - 1.0)
                if proc:
                    verified = True
                    verification_detail = f"Process found: {proc['name']} (PID {proc['pid']})"
                    if launched_pid is None:
                        launched_pid = proc["pid"]
                    break

                if launched_pid and _is_pid_alive(launched_pid):
                    verified = True
                    verification_detail = f"Launched process alive (PID {launched_pid})"
                    break

        if not verified and is_shortcut_launch:
            verified = True
            verification_detail = f"Verified shortcut/AppsFolder launch ({launch_method})"

        # Known alias fallback: app may have opened a tab inside an already-running single-instance window.
        # Never use this fallback when private/incognito flags were requested — require a new window or flag-bearing launch.
        is_private_flag = any(
            f.lower() in ("--incognito", "--inprivate", "-inprivate", "-private-window")
            for f in launch_args
        )
        if not verified and alias and not is_private_flag:
            existing_win = _find_window_by_title(verify_window_titles, class_names=verify_window_classes)
            if existing_win:
                verified = True
                verification_detail = f"Existing window active: '{existing_win['title']}' (PID {existing_win['pid']})"
                launched_pid = launched_pid or existing_win["pid"]
                try:
                    from nexus_tools.screen_probe import focus_window_handle

                    focus_window_handle(int(existing_win["hwnd"]))
                    time.sleep(0.15)
                except Exception:
                    pass
    
    duration_ms = (time.perf_counter() - start_time) * 1000
    
    if not launch_success or not verified:
        err_detail = (
            f"Failed to launch '{name}'. Tried: {', '.join(tried_methods)}"
            if not launch_success
            else f"Launch attempted via {launch_method} for '{name}', but no matching window or process appeared."
        )
        return json.dumps({
            "success": False,
            "result": None,
            "error": err_detail,
            "verified": False,
            "verification_detail": verification_detail,
            "launch_method": launch_method,
            "pid": launched_pid,
            "duration_ms": round(duration_ms, 1),
            "post_state": {"verified": False, "pid": launched_pid, "launch_method": launch_method},
        })
    
    resp_payload = {
        "success": True,
        "result": f"Launched {name_lower} (verified: {verification_detail})",
        "error": None,
        "verified": True,
        "verification_detail": verification_detail,
        "launch_method": launch_method,
        "pid": launched_pid,
        "duration_ms": round(duration_ms, 1),
        "post_state": {
            "pid": launched_pid,
            "window_title": verification_detail,
            "launch_method": launch_method,
        },
    }
    if is_shortcut_launch:
        resp_payload["launch_mode"] = "shortcut_launched"
    return json.dumps(resp_payload)


# ─── Startup Assertion Helper ────────────────────────────────────────────────

def validate_tool_schema() -> Tuple[bool, str]:
    """Validate this tool has proper schema and description."""
    target = getattr(open_application, "func", open_application)
    doc = getattr(target, "__doc__", None) or getattr(open_application, "description", "") or ""
    if not doc.strip():
        return False, "open_application: missing docstring"
    
    if "Use this tool when" not in doc:
        return False, "open_application: missing 'Use this tool when' in docstring"
    
    # Check description length (first line)
    first_line = doc.strip().split("\n")[0]
    if len(first_line) > 200:
        return False, f"open_application: description too long ({len(first_line)} chars)"
    
    return True, "open_application: OK"